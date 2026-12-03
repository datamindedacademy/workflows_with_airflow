"""Tiny stdlib-only client for the Conveyor and Conveyor-managed Airflow REST APIs.

Shared by conveyor_container_logs.py and conveyor_wait_run.py. Not meant to be
run directly.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONVEYOR_URL = os.environ.get("CONVEYOR_URL", "https://app.conveyordata.com").rstrip("/")
TOKEN_SCRIPT = Path(__file__).with_name("conveyor-airflow-token.sh")

EXIT_SETUP = 3


class SetupError(Exception):
    """Auth, environment or project could not be resolved."""


def die_setup(msg: str) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(EXIT_SETUP)


def quote(value: str) -> str:
    """URL-encode a path segment (dag run ids contain '+', ':' and '.')."""
    return urllib.parse.quote(value, safe="")


def get_token() -> str:
    token = os.environ.get("CONVEYOR_TOKEN")
    if token:
        return token
    proc = subprocess.run([str(TOKEN_SCRIPT)], capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        raise SetupError(proc.stderr.strip() or "could not obtain a Conveyor token")
    return proc.stdout.strip()


class Client:
    def __init__(self, env: str, token: str | None = None):
        self.env = env
        self.token = token or get_token()
        self.airflow_base = f"{CONVEYOR_URL}/environments/{quote(env)}/airflow/api/v2"
        self.conveyor_base = f"{CONVEYOR_URL}/api/v2"
        self._env_id: str | None = None
        self._project_ids: dict[str, str] = {}

    # -- low level ---------------------------------------------------------
    def request(self, method: str, url: str, params: dict | None = None, body: dict | None = None):
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            if clean:
                url = f"{url}?{urllib.parse.urlencode(clean)}"
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:500]
            if e.code in (401, 403):
                raise SetupError(f"{e.code} on {method} {url}: {detail}") from e
            raise RuntimeError(f"{e.code} on {method} {url}: {detail}") from e
        return json.loads(raw) if raw else {}

    def airflow(self, method: str, path: str, **kw):
        return self.request(method, f"{self.airflow_base}{path}", **kw)

    def conveyor(self, method: str, path: str, **kw):
        return self.request(method, f"{self.conveyor_base}{path}", **kw)

    # -- name -> id resolution --------------------------------------------
    def env_id(self) -> str:
        if self._env_id is None:
            envs = self.conveyor("GET", "/environments").get("environments", [])
            match = [e["id"] for e in envs if e.get("name") == self.env]
            if not match:
                names = ", ".join(sorted(e.get("name", "?") for e in envs))
                raise SetupError(f"environment {self.env!r} not found (have: {names})")
            self._env_id = match[0]
        return self._env_id

    def project_id(self, project: str) -> str:
        if project not in self._project_ids:
            projects = self.conveyor("GET", "/projects").get("projects", [])
            match = [p["id"] for p in projects if p.get("name") == project]
            if not match:
                raise SetupError(f"project {project!r} not found or not visible to you")
            self._project_ids[project] = match[0]
        return self._project_ids[project]

    # -- Conveyor task executions -------------------------------------------
    def task_last_run(self, project: str, dag_id: str, run_id: str, task_id: str) -> dict | None:
        """Conveyor's view of an Airflow task instance: applicationId, podId, phase, ..."""
        path = (
            f"/environments/{self.env_id()}/projects/{self.project_id(project)}"
            f"/pipeline/{quote(dag_id)}/dag_run_id/{quote(run_id)}/tasks"
        )
        tasks = self.conveyor("GET", path, params={"taskId": task_id}).get("tasks", [])
        return tasks[0].get("lastRun") if tasks else None

    def application_logs(
        self,
        project: str,
        application_id: str,
        pod_id: str | None = None,
        pod_type: str | None = None,
        filter_pattern: str | None = None,
    ):
        """Yield log entries ({timestamp, message, ...}) for an application run, all pages."""
        path = (
            f"/environments/{self.env_id()}/projects/{self.project_id(project)}"
            f"/application_runs_by_id/{quote(application_id)}/logs"
        )
        params = {
            "podId": pod_id,
            "podType": pod_type,
            "filterPattern": filter_pattern,
            "startFromHead": "true",
        }
        seen_tokens = set()
        while True:
            page = self.conveyor("GET", path, params=params)
            yield from page.get("logs") or []
            token = page.get("nextToken")
            if not token or token in seen_tokens or not page.get("logs"):
                return
            seen_tokens.add(token)
            params["nextToken"] = token


def default_env() -> str | None:
    return os.environ.get("CONVEYOR_ENV")
