#!/usr/bin/env python3
"""Trigger a DAG run on Conveyor-managed Airflow and/or wait for it to finish.

Polls the DAG run, its task instances and, when --project is given, the
Conveyor pod phase of container tasks so a pod stuck in Pending is detected.

Examples:
  # Trigger a manual run and wait for it
  conveyor_wait_run.py run --env $CONVEYOR_ENV --project <project> --dag <dag_id>

  # Wait for an existing run
  conveyor_wait_run.py wait --env $CONVEYOR_ENV --project <project> --dag <dag_id> \
      --run '<dag_run_id>'

Exit codes: 0 success, 1 run failed, 2 stuck or timed out, 3 setup/auth problem.
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
import time

from _conveyor_api import Client, SetupError, default_env, die_setup, quote

EXIT_OK, EXIT_FAILED, EXIT_STUCK = 0, 1, 2
ACTIVE_TI_STATES = {"queued", "scheduled", "running", "up_for_retry", "up_for_reschedule", "deferred", "restarting"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "wait"):
        p = sub.add_parser(name)
        p.add_argument("--env", default=default_env(), help="Conveyor environment (default: $CONVEYOR_ENV)")
        p.add_argument("--project", help="Conveyor project name; enables pod-phase (Pending) detection")
        p.add_argument("--dag", required=True)
        p.add_argument("--timeout", type=int, default=1800, help="seconds before giving up (exit 2)")
        p.add_argument("--interval", type=int, default=15, help="seconds between polls")
        p.add_argument(
            "--pending-grace", type=int, default=300, help="seconds a pod or run may stay pending before exit 2"
        )
        if name == "wait":
            p.add_argument("--run", required=True, help="dag_run_id (not URL-encoded)")
        else:
            p.add_argument("--conf", default="{}", help="JSON conf for the triggered run")
            p.add_argument(
                "--logical-date",
                default=None,
                help="logical date (RFC3339) for the run; default none, like a manual trigger without a date. "
                "Use 'now' for the current time. A date after the DAG's end_date creates a run without tasks.",
            )
    return parser


def log(msg: str) -> None:
    print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def trigger(client: Client, dag_id: str, conf: str, logical_date: str | None) -> str:
    import json

    info = client.airflow("GET", f"/dags/{quote(dag_id)}")
    if info.get("is_paused"):
        log(f"warning: {dag_id} is paused; the run will stay queued until you unpause it")
    if logical_date == "now":
        logical_date = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    run = client.airflow(
        "POST", f"/dags/{quote(dag_id)}/dagRuns", body={"logical_date": logical_date, "conf": json.loads(conf)}
    )
    log(f"triggered {dag_id} run {run['dag_run_id']}")
    return run["dag_run_id"]


def wait(client: Client, args, run_id: str) -> int:
    dag_path = f"/dags/{quote(args.dag)}/dagRuns/{quote(run_id)}"
    start = time.monotonic()
    pending_since: dict[str, float] = {}
    last_summary = None
    while True:
        elapsed = time.monotonic() - start
        run = client.airflow("GET", dag_path)
        state = run.get("state")
        tis = client.airflow("GET", f"{dag_path}/taskInstances").get("task_instances", [])
        summary = ", ".join(sorted(f"{ti['task_id']}={ti.get('state')}" for ti in tis)) or "no task instances"
        if summary != last_summary:
            log(f"run {state}: {summary}")
            last_summary = summary

        if state == "success":
            if not tis:
                log(
                    f"warning: {run_id} succeeded without any task instances: its logical date is probably "
                    "outside the DAG's start_date/end_date, so nothing actually ran"
                )
            log(f"SUCCESS {args.dag} {run_id}")
            return EXIT_OK
        if state == "failed":
            failed = [f"{ti['task_id']} (try {ti.get('try_number')})" for ti in tis if ti.get("state") == "failed"]
            log(f"FAILED {args.dag} {run_id}: {', '.join(failed) or 'no failed task instances'}")
            return EXIT_FAILED

        # A run whose task instances are never scheduled usually means
        # max_active_runs is saturated or the DAG is paused.
        if state == "queued" or (tis and all(ti.get("state") is None for ti in tis)):
            pending_since.setdefault("__run__", time.monotonic())
            if time.monotonic() - pending_since["__run__"] > args.pending_grace:
                log(f"STUCK: run {run_id} not scheduled for {args.pending_grace}s (paused? max_active_runs?)")
                return EXIT_STUCK
        else:
            pending_since.pop("__run__", None)

        if args.project:
            for ti in tis:
                if ti.get("state") not in ACTIVE_TI_STATES:
                    pending_since.pop(ti["task_id"], None)
                    continue
                try:
                    last = client.task_last_run(args.project, args.dag, run_id, ti["task_id"])
                except RuntimeError:
                    last = None  # not a container task, or not visible yet
                phase = (last or {}).get("phase")
                if phase and phase.lower() == "pending":
                    first = pending_since.setdefault(ti["task_id"], time.monotonic())
                    if time.monotonic() - first > args.pending_grace:
                        log(
                            f"STUCK: {ti['task_id']} pod {last.get('podId')} Pending for "
                            f">{args.pending_grace}s (application {last.get('applicationId')})"
                        )
                        return EXIT_STUCK
                else:
                    pending_since.pop(ti["task_id"], None)

        if elapsed > args.timeout:
            log(f"TIMEOUT after {args.timeout}s; last state {state}: {summary}")
            return EXIT_STUCK
        time.sleep(args.interval)


def main() -> None:
    args = build_parser().parse_args()
    if not args.env:
        die_setup("no environment: pass --env or set CONVEYOR_ENV")
    try:
        client = Client(args.env)
        run_id = trigger(client, args.dag, args.conf, args.logical_date) if args.command == "run" else args.run
        sys.exit(wait(client, args, run_id))
    except SetupError as e:
        die_setup(str(e))


if __name__ == "__main__":
    main()
