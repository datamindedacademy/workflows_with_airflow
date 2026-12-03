---
name: conveyor-airflow
description: >-
  Monitor and operate Conveyor-managed Airflow (DAG runs, task instances,
  try-level logs, container/task-execution logs, clearing stuck runs, triggering
  runs, deploying a project) via the conveyor CLI and the Airflow and Conveyor
  REST APIs using a Conveyor access token. Use when asked to deploy an exercise,
  check a DAG run, monitor a pipeline, debug a failed task, read task logs or
  container logs, unstick/clear Airflow runs, or trigger a DAG in Conveyor.
  Triggers on "Conveyor", "Airflow", "DAG", "deploy", "dag run", "task
  instance", "pipeline run", "container logs", "task execution logs",
  "trigger dag", "stuck run", "max_active_runs".
---

# Conveyor Airflow operations

Conveyor hosts one Airflow per environment behind
`https://app.conveyordata.com/environments/<env>/airflow`. Its REST API
(Airflow 3, paths under `/api/v2`) is reachable with a Conveyor access token as
a bearer token. This skill covers fetching that token, deploying, and the
common read/operate workflows.

Environment: use `$CONVEYOR_ENV` unless the user names another one. If it is
not set, ask the user which environment to use; never guess production.

## 0. This course repository

- The Conveyor project lives in `workspace/` (its `.conveyor/project.yaml` is
  created per participant and is not committed). DAG files go in
  `workspace/dags/`; container code in `workspace/src/`, built by
  `workspace/Dockerfile`.
- Every participant deploys their own project into the same environment, so
  all DAG ids are prefixed with the project name:
  `dag_id=f"{PROJECT}_<exercise>"` where `PROJECT = Path(__file__).parent.name`
  (Conveyor mounts DAGs at `/opt/airflow/dags/<project-name>/`). Asset names
  and URIs carry the same prefix. Filter the DAG list on that prefix to find
  your own DAGs.
- Deploy loop, from `workspace/`:

  ```bash
  cp exercises/0_hello_airflow.py dags/
  conveyor build && conveyor deploy --env "$CONVEYOR_ENV" --wait
  ```

  `conveyor build` builds the image (needs Docker) and validates the DAGs;
  `conveyor deploy` deploys the latest build. `conveyor project
  validate-dags` only runs the validation.
- The project name: `yq -r .name workspace/.conveyor/project.yaml`
  (or `grep '^name:' workspace/.conveyor/project.yaml`).

## 1. Get a token (do this first)

Use the helper script; it reuses the token the Conveyor CLI cached during
`conveyor auth login` and refreshes it when possible:

```bash
TOKEN="$(.claude/skills/conveyor-airflow/scripts/conveyor-airflow-token.sh)"
ENV="${CONVEYOR_ENV:?set CONVEYOR_ENV}"
BASE="https://app.conveyordata.com/environments/${ENV}/airflow"
```

Equivalent one-liner without the script:

```bash
TOKEN="$(conveyor auth get --quiet | jq -r '.access_token')"
```

If token fetch fails (exit 4), a human must authenticate **once** in a
terminal in this environment (agents have no TTY, so `conveyor auth login`
cannot be completed by the agent):

```bash
conveyor auth login
```

After that the cached token is reusable headlessly until it expires.

All calls use: `-H "Authorization: Bearer $TOKEN"`.

## 1a. Discover a repository workflow before operating it

When the caller asks to verify a workflow rather than a single known run,
inspect the repository before selecting DAGs:

1. Read DAG source, deployment configuration (`.conveyor/project.yaml`,
   `Dockerfile`) and workflow documentation. Identify schedules, assets
   consumed/published, and task ownership.
2. Use the DAG list and DAG details to confirm deployed ids and paused/import
   state. Do not infer DAG relationships from names alone.
3. Identify an entry DAG and downstream consumers. Trigger only an entry DAG
   that is explicitly safe to run manually; observe scheduled and
   asset-triggered consumers through their real dependency runs.
4. Correlate downstream runs to the entry run via logical date, triggering
   asset events, and timing. Do not report an unrelated scheduled run as a
   successful cascade.

## 2. Find a DAG

```bash
curl -s -H "Authorization: Bearer $TOKEN" "$BASE/api/v2/dags?limit=500&dag_id_pattern=<pattern>" \
  | jq -r '.dags[] | "\(.dag_id)\tpaused=\(.is_paused)"'

# Import errors (a DAG that does not show up usually has one)
curl -s -H "Authorization: Bearer $TOKEN" "$BASE/api/v2/importErrors" \
  | jq -r '.import_errors[] | "\(.filename)\n\(.stack_trace)\n"'
```

Unpause a DAG:

```bash
curl -s -X PATCH -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  "$BASE/api/v2/dags/<dag_id>" -d '{"is_paused": false}'
```

## 3. List recent runs

```bash
curl -s -H "Authorization: Bearer $TOKEN" \
  "$BASE/api/v2/dags/<dag_id>/dagRuns?limit=10&order_by=-logical_date" \
  | jq -r '.dag_runs[] | "\(.logical_date)\t\(.state)\t\(.dag_run_id)"'
```

Run ids often contain `+`, `:` and `.`; URL-encode them when putting them in a path:

```bash
ENC="$(python3 -c 'import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=""))' "$RUN")"
```

## 4. Inspect task instances and logs

```bash
# States for one run
curl -s -H "Authorization: Bearer $TOKEN" \
  "$BASE/api/v2/dags/<dag_id>/dagRuns/$ENC/taskInstances" \
  | jq -r '.task_instances[] | "\(.state)\t\(.task_id)\ttry=\(.try_number)"'

# Try-level log (full content)
curl -s -H "Authorization: Bearer $TOKEN" \
  "$BASE/api/v2/dags/<dag_id>/dagRuns/$ENC/taskInstances/<task_id>/logs/<try_number>?full_content=true"
```

For tasks that run inside Airflow (BashOperator, PythonOperator, `@task`) the
try-level log holds the output. For `ConveyorContainerOperatorV2` tasks it is
a short stub; the application output is in the container logs below.

## 4b. Container / task-execution logs (Conveyor UI: Details → Conveyor task executions)

These are the container/pod stdout for the underlying application run, served
by Conveyor's own REST API (`https://app.conveyordata.com/api/v2/...`, same
bearer token). Use them when the Airflow log is a stub or you need what the
code actually printed (row counts, paths, stack traces).

Easiest: use the helper (resolves env/project names to ids and pages the logs):

```bash
# Full container logs for an Airflow task instance:
python3 .claude/skills/conveyor-airflow/scripts/conveyor_container_logs.py logs \
  --env "$CONVEYOR_ENV" --project <project_name> \
  --dag <dag_id> --run "<dag_run_id>" --task <task_id>

# Just the application-run metadata (applicationId, podId, phase, image):
python3 .claude/skills/conveyor-airflow/scripts/conveyor_container_logs.py resolve-task \
  --env "$CONVEYOR_ENV" --project <project_name> \
  --dag <dag_id> --run "<dag_run_id>" --task <task_id>

# If you already know the Conveyor application run id:
python3 .claude/skills/conveyor-airflow/scripts/conveyor_container_logs.py logs \
  --env "$CONVEYOR_ENV" --project <project_name> --application-id <application_id>
```

Useful flags: `--timestamps` (prefix each line), `--filter <pattern>`
(server-side filter), `--pod-type driver|executor` (Spark runs),
`--pod-id <id>` (a specific pod).

Under the hood (raw REST, if you need it):

```bash
# env/project names -> ids
ENVID=$(curl -s -H "Authorization: Bearer $TOKEN" \
  "https://app.conveyordata.com/api/v2/environments" \
  | jq -r --arg env "$CONVEYOR_ENV" '.environments[] | select(.name==$env) | .id')
PROJID=$(curl -s -H "Authorization: Bearer $TOKEN" \
  "https://app.conveyordata.com/api/v2/projects" \
  | jq -r '.projects[] | select(.name=="<project_name>") | .id')

# task instance -> applicationId (+ podId)
curl -s -H "Authorization: Bearer $TOKEN" \
  "https://app.conveyordata.com/api/v2/environments/$ENVID/projects/$PROJID/pipeline/<dag_id>/dag_run_id/$ENC/tasks?taskId=<task_id>" \
  | jq '.tasks[0].lastRun | {applicationId, podId, phase, containerImage}'

# container logs (paginate with nextToken)
curl -s -H "Authorization: Bearer $TOKEN" \
  "https://app.conveyordata.com/api/v2/environments/$ENVID/projects/$PROJID/application_runs_by_id/<applicationId>/logs?podId=<podId>&startFromHead=true" \
  | jq -r '.logs[] | "\(.timestamp) \(.message)"'
```

Related endpoints on the same base: `.../application_runs_by_id/<id>/download_logs_url`
(full-log download URL) and `.../application_runs_by_id/<id>/analyzed_by_ai`
(Conveyor's AI log analysis).

## 5. Trigger a run

```bash
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  "$BASE/api/v2/dags/<dag_id>/dagRuns" \
  -d '{"logical_date": null, "conf": {}}'
```

`logical_date: null` behaves like a manual trigger without a date. If you pass a
date, keep it inside the DAG's `start_date`/`end_date`: a run dated after the
`end_date` (exercise 3's processing DAG has one) is created *without task
instances* and "succeeds" immediately without doing anything.

### Trigger + wait in one step (with stuck-Pending detection)

`scripts/conveyor_wait_run.py` triggers a manual run (or waits on an existing
run) and polls task states plus the Conveyor pod phase. Exit `0` is success,
`1` is failure, `2` is stuck/timeout, and `3` is setup/auth failure.

```bash
python3 .claude/skills/conveyor-airflow/scripts/conveyor_wait_run.py run \
  --env "$CONVEYOR_ENV" --project <project_name> --dag <dag_id> \
  --timeout 1800 --interval 15 --pending-grace 300

python3 .claude/skills/conveyor-airflow/scripts/conveyor_wait_run.py wait \
  --env "$CONVEYOR_ENV" --project <project_name> --dag <dag_id> --run '<dag_run_id>'
```

Remember that some course DAGs fail or skip tasks **on purpose** (exercises
5, 6, 7): a failed run there can be the expected outcome.

## 6. Clear stuck / zombie runs (unblock the scheduler)

Symptom: new scheduled runs stop appearing; several runs sit in `running` with
all task instances in state `null` (never scheduled). This is usually
`max_active_runs` saturation: the stuck runs occupy every active-run slot.

Diagnose:

```bash
curl -s -H "Authorization: Bearer $TOKEN" "$BASE/api/v2/dags/<dag_id>" \
  | jq '{max_active_runs, is_paused, has_import_errors}'
```

Free the slots by marking each stuck run failed (PATCH state):

```bash
curl -s -X PATCH -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  "$BASE/api/v2/dags/<dag_id>/dagRuns/$ENC" -d '{"state":"failed"}'
```

Once slots are free the scheduler resumes; trigger a run (section 5) if you need
immediate processing rather than waiting for the next schedule.

**Caution:** changing run state is a write operation on shared infrastructure.
Only touch runs of DAGs that belong to the user's own project (check the
prefix), only clear runs you understand to be stuck, avoid production
environments unless explicitly asked, and tell the user which run ids you
changed.

## 7. Monitor, remediate, redeploy, and resume

Use this workflow when asked to monitor a Conveyor run or discovered workflow
for a bounded period, fix failures, redeploy, and continue monitoring. Discover
the workflow topology, project name and target environment; do not hard-code
them from another project.

### Inputs

Collect only missing inputs: target environment; an existing `(dag_id,
dag_run_id)` or entry DAG; Conveyor project; observation window (one hour by
default); and retry/write authorization. Do not operate against production
unless explicitly named.

### Monitor

1. Determine entry DAGs, scheduled or asset-triggered consumers, and success
   evidence from repository configuration and Airflow metadata.
2. Poll target runs every 15-60 seconds, using `conveyor_wait_run.py wait` for
   an existing run or `run` for a fresh entry run. Continue for the requested
   window after initial success so downstream failures are visible.
3. Treat a skipped/no-op run that did not publish its required asset as not
   verified. For a stuck `Pending` pod, mark only that known run failed and
   retrigger it once.
4. Keep the agent session active for the observation window. If the session
   terminates, report the last observed state and resume command; Conveyor
   runs continue independently.

### Repair and redeploy

On a failed or stuck run, record the environment, DAG id, run id, failed task,
try number, state, and timestamp. Read the logs (section 4 or 4b), map the
task to its file in `dags/` or `src/`, and make the smallest root-cause fix.
Run a focused check before deploying (`conveyor project validate-dags`, ruff).

Redeploy from the project folder:

```bash
conveyor build && conveyor deploy --env "$CONVEYOR_ENV" --wait
```

Confirm the deployed DAG reflects the change (DAG details or the code view),
retry the appropriate run according to the agreed policy, then resume
monitoring. Stop after three remediation rounds and report the evidence rather
than making a fourth speculative fix. Do not commit, push, create merge
requests, or deploy to production unless explicitly requested.

## Debugging priorities

1. Auth / environment / URL correctness first.
2. Import errors and scheduling state (paused? max_active_runs? import errors?).
3. Task failure root cause: read the try-level log or the **container logs**
   (section 4b) for what the code actually printed, then map failed
   `task_id`s to repo code.
4. Propose the smallest safe, testable fix.

## Response style

- Findings first, highest severity first.
- Cite the exact `dag_run_id` and `task_id`s used for conclusions.
- Include try-level evidence (try_number, timestamps, key log markers).
- If blocked, state what is missing and the fastest command to unblock.
