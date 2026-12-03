#!/usr/bin/env python3
"""Read Conveyor container (task execution) logs for an Airflow task instance.

These are the logs the Conveyor UI shows under Details -> Conveyor task
executions: the stdout of the container, not Airflow's own try-level log.

Examples:
  # Full container logs for an Airflow task instance
  conveyor_container_logs.py logs --env $CONVEYOR_ENV --project <project> \
      --dag <dag_id> --run '<dag_run_id>' --task <task_id>

  # Only the application-run metadata (applicationId, podId, phase, image)
  conveyor_container_logs.py resolve-task --env $CONVEYOR_ENV --project <project> \
      --dag <dag_id> --run '<dag_run_id>' --task <task_id>

  # When you already know the Conveyor application run id
  conveyor_container_logs.py logs --env $CONVEYOR_ENV --project <project> \
      --application-id <application_id>

Exit codes: 0 ok, 1 nothing found, 3 setup/auth problem.
"""

from __future__ import annotations

import argparse
import json
import sys

from _conveyor_api import Client, SetupError, default_env, die_setup


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser, task_required: bool) -> None:
        p.add_argument("--env", default=default_env(), help="Conveyor environment (default: $CONVEYOR_ENV)")
        p.add_argument("--project", required=True, help="Conveyor project name")
        p.add_argument("--dag", required=task_required)
        p.add_argument("--run", required=task_required, help="dag_run_id (not URL-encoded)")
        p.add_argument("--task", required=task_required)

    resolve = sub.add_parser("resolve-task", help="print the Conveyor application run of a task instance")
    common(resolve, task_required=True)

    logs = sub.add_parser("logs", help="print container logs")
    common(logs, task_required=False)
    logs.add_argument("--application-id", help="skip task resolution and use this application run id")
    logs.add_argument("--pod-id", help="only this pod")
    logs.add_argument("--pod-type", choices=["driver", "executor"], help="Spark runs: driver or executor pods")
    logs.add_argument("--filter", dest="filter_pattern", help="server-side filter pattern")
    logs.add_argument("--timestamps", action="store_true", help="prefix each line with its timestamp")
    return parser


def resolve(client: Client, args) -> dict:
    last_run = client.task_last_run(args.project, args.dag, args.run, args.task)
    if not last_run:
        print(
            f"no Conveyor task execution found for {args.dag} / {args.run} / {args.task} "
            "(is it a container task, and has it started?)",
            file=sys.stderr,
        )
        sys.exit(1)
    return last_run


def main() -> None:
    args = build_parser().parse_args()
    if not args.env:
        die_setup("no environment: pass --env or set CONVEYOR_ENV")
    try:
        client = Client(args.env)
        if args.command == "resolve-task":
            run = resolve(client, args)
            keys = ("applicationId", "podId", "phase", "containerImage")
            print(json.dumps({k: run.get(k) for k in keys} | {"raw": run}, indent=2))
            return

        app_id, pod_id = args.application_id, args.pod_id
        if not app_id:
            if not (args.dag and args.run and args.task):
                die_setup("pass --application-id, or --dag, --run and --task")
            run = resolve(client, args)
            app_id = run.get("applicationId")
            pod_id = pod_id or run.get("podId")
        count = 0
        for entry in client.application_logs(
            args.project, app_id, pod_id=pod_id, pod_type=args.pod_type, filter_pattern=args.filter_pattern
        ):
            message = entry.get("message", "").rstrip("\n")
            print(f"{entry.get('timestamp', '')} {message}" if args.timestamps else message)
            count += 1
        if count == 0:
            print(f"no log lines for application run {app_id}", file=sys.stderr)
            sys.exit(1)
    except SetupError as e:
        die_setup(str(e))


if __name__ == "__main__":
    main()
