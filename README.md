# Orchestrating work with Apache Airflow

[![Dataminded Academy](https://raw.githubusercontent.com/datamindedacademy/branding/main/assets/badge.svg)](https://github.com/datamindedacademy)

## Repository description

This code repository contains exercises that go with the [Data Minded
Academy](https://www.dataminded.academy/) workshop on "Orchestrating work with
[Apache Airflow](https://airflow.apache.org/)".

## Workshop topic introduction

Data transformation pipelines rarely run by themselves. There are typically
boundary conditions at play, like "we first need to have the results from this
API, before we can upload the data to the database". Such workflows can be
coded as part of your pipeline, but you risk creating an intangible mess that
won't allow you to continue from halfway if an error occurred only halfway
through. Learn about Apache Airflow, one of the most popular ways to
orchestrate work, while allowing for a pleasant dashboard to follow up the
daily progress of tasks that had to be completed.

## Getting started

This version of the course runs on [Conveyor](https://docs.conveyordata.com/),
a managed data platform that hosts one Airflow 3 (3.3) per environment. You
won't run Airflow yourself: every participant gets their **own Conveyor
project**, deploys DAG files into it, and watches them run in the shared
Airflow of the training environment.

Your trainer gives you:

- access to Conveyor, and
- the name of the training environment (below: `<training-env>`).

### 1. Pick where you work

**Option A: GitHub Codespaces.** Click the button to start a workspace with
Python, Docker and the `conveyor` CLI preinstalled. VS Code opens in the
`workspace` folder.

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/datamindedacademy/workflows_with_airflow)

**Option B: the Conveyor IDE.** A VS Code in the browser, running inside
Conveyor. Create your project first (step 2) with the IDE options, then:

```shell
conveyor ide create --env <training-env>
```

The IDE clones the repository's default branch and opens the `workspace`
folder; [`workspace/ide.yaml`](workspace/ide.yaml) installs the tools it needs.

### 2. Log in and create your project

```shell
conveyor auth login                      # opens a browser once
export CONVEYOR_ENV=<training-env>       # used by the commands below
cd workspace
conveyor project create --name airflow-training-<your-name>
```

For the Conveyor IDE, add
`--git-repo https://github.com/datamindedacademy/workflows_with_airflow --git-sub-folder workspace`
to the `project create` command.

This writes `workspace/.conveyor/project.yaml`, which ties the folder to your
project. It is not committed: everyone has their own.

### 3. The deploy loop

`workspace` is your Conveyor project:

| Path | What it is |
|---|---|
| `exercises/` | the exercise DAGs you work on |
| `dags/` | what gets deployed: copy an exercise here |
| `src/`, `Dockerfile` | code that runs *in a container* as a task, with its own dependencies (exercise 1) |
| `ide.yaml` | Conveyor IDE configuration |

The solutions live one level up, in `../solutions`.

To deploy a DAG:

```shell
cp exercises/0_hello_airflow.py dags/
conveyor build && conveyor deploy --env $CONVEYOR_ENV --wait
```

`conveyor build` validates your DAGs (import errors fail the build) and
builds the image in `Dockerfile`; `conveyor deploy` puts the build live in
the environment's Airflow. Then open the environment in the Conveyor UI and
click through to Airflow. A deploy takes a minute or two, not seconds: check
a DAG locally before you deploy it.

If `conveyor build` fails with `PermissionError: ... /opt/airflow/dags/<project>/.airflowignore`,
the DAG validation container can't read the copy of your DAGs the CLI makes
in `$TMPDIR`. The devcontainer already points `TMPDIR` at `~/.cache/tmp`;
elsewhere, run `export TMPDIR=~/.cache/tmp && mkdir -p $TMPDIR` first.

A new DAG shows up in Airflow about a minute after the deploy, **paused**:
unpause it in the UI. Container tasks can sit in *queued* for a few minutes
while Conveyor starts a node for them.

### Your DAGs among everyone else's

All participants share the environment's Airflow, so names must be unique.
Every exercise prefixes its DAG ids (and asset names) with your project
name:

```python
PROJECT = Path(__file__).parent.name   # Conveyor puts your DAGs in dags/<project-name>/
...
dag_id=f"{PROJECT}_0_hello_airflow"
```

Search for `airflow-training-<your-name>` in the DAG list to find yours.

### Logs

- Tasks that run inside Airflow (Bash, Python, `@task`): the task's log in
  the Airflow UI.
- Container tasks (`ConveyorContainerOperatorV2`): the Conveyor UI, under the
  run's *Details > Conveyor task executions*.

### Using Claude Code

The repository has a `conveyor-airflow` skill in
[`.claude/skills/conveyor-airflow`](.claude/skills/conveyor-airflow/SKILL.md).
Claude Code can use it to deploy, trigger runs, and read task and container
logs for you after you have run `conveyor auth login` once.

## Exercises

The exercises build on each other in the order below: scheduling, including
event-driven scheduling with assets, first (2-3), then DAG-authoring
patterns, branching, trigger rules and retries (4-7), then templating,
cross-DAG sensors and XComs/TaskFlow (8-10). The slides group them into five
stops: 0, 1, 2-3, 4-7 and 8-10. Exercises 3b and 12 are extras for fast
finishers; the slides don't teach them.

| # | Exercise | Topic | Concepts |
|---|---|---|---|
| 0 | `0_hello_airflow` | Your first DAG | DAG object, operators, task dependencies, deploying a DAG file |
| 1 | `1_investing` | Top-level code cost | DAG-file parsing cost, why heavy work at import time hurts, running task code in a container with `ConveyorContainerOperatorV2` |
| 2 | `2_birthday` | Scheduling basics | `schedule` presets vs. cron expressions, aligning `start_date`, `catchup=False` |
| 3 | `3_reporting_asset_dependence` | Event-driven scheduling with assets | Data-aware scheduling (`Asset`/outlets), contrast with exercise 2's cron schedule |
| 3b | `3b_reporting_asset_decorator` *(stretch)* | Asset-first pipelines | Rebuilding exercise 3 with the `@asset` decorator, asset-to-asset scheduling |
| 4 | `4_repetition` | DRY DAGs | Generating tasks/dependencies programmatically instead of copy-pasting |
| 5 | `5_saturday` | Catchup, backfills & branching | `catchup=True`, backfill windows, logical/execution date vs. `datetime.now()`, skipped vs. failed states, joining a branch |
| 6 | `6_failing_tasks` | Trigger rules | Default `ALL_SUCCESS`, `ALL_DONE`/`ONE_SUCCESS`, letting downstream work survive an upstream failure |
| 7 | `7_ignoring_failure` | Trigger rules with retries & branching | How retries interact with trigger rules, recombining a branch's skipped/succeeded paths |
| 8 | `8_birthday_full` | Templating with Jinja | Jinja-templated fields, `data_interval_end` (the run's date) vs. wall-clock time |
| 9 | `9_reporting_sensor` | Cross-DAG dependencies: sensors | `ExternalTaskSensor` (and Conveyor's cross-environment variant), why schedules must line up across DAGs, `execution_delta` |
| 10 | `10_xcoms_classicapi` / `10_xcoms_taskflowapi` | XComs & dynamic task mapping | Passing data via XCom, `.expand()`, classical API vs. TaskFlow API |
| 12 | `12_remembering` *(extra)* | How Airflow remembers | XCom vs. `task_state_store` (across retries) vs. `asset_state_store` (across runs), watermarks for incremental loads |

## What's next

Once you've worked through these exercises, you've covered DAG
structure, scheduling, templating, trigger rules, cross-DAG
dependencies, XComs, and running task code in containers. A few more core Airflow
concepts are worth exploring on your own from here:

- **Sensor mechanics** — go back to `9_reporting_sensor` and make its
  `ExternalTaskSensor` deferrable with `deferrable=True`. Compare how
  that behaves versus the default `poke` mode: the task goes to the
  *deferred* state and hands the waiting to the triggerer, freeing its
  worker slot. Look up `timeout` and `soft_fail` while you're there. A
  sensor stuck poking is a classic way to quietly starve an entire
  Airflow instance of worker slots. (`mode="reschedule"` is the older
  middle ground, for sensors that don't support deferring.)
- **Configuration and secrets** — on Conveyor, config and credentials
  reach your code as environment variables of a container task:
  `ConveyorContainerOperatorV2(env_vars={...})`. Plain values are
  strings; secrets are references such as
  `AWSSecretsManagerValue(name=...)` or `AzureKeyVaultValue(...)`
  (`from conveyor.secrets import ...`), resolved when the container
  starts, so the secret never appears in your DAG file or in Airflow.
  Compare that with hardcoding a password in a DAG file, a classic
  security review finding.
- **Failure notifications** — add an `on_failure_callback` to one of
  the trigger-rule DAGs (6 or 7) and watch it fire when a task fails.
  It accepts a plain function or a notifier such as `SmtpNotifier`
  (the smtp provider is one of the few providers Conveyor's Airflow
  ships); notifiers replace the old `email_on_failure` argument. Then try a
  `DeadlineAlert` (`from airflow.sdk import DeadlineAlert`), which
  fires when a run is *late* rather than when it fails. Reliable
  alerting is a big part of "orchestrating work" once you're past the
  tutorial stage.

It's also worth reading up on Airflow's architecture (API server,
scheduler, DAG processor, triggerer, workers, executor types) even though there's no exercise
for it here. Conveyor runs Airflow with the Kubernetes executor: every task
gets its own pod, and all projects in an environment share one scheduler
([how it works](https://docs.conveyordata.com/background-information/how-it-works-on-conveyor/airflow)).
