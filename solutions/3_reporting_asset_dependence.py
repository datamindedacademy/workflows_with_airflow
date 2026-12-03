from pathlib import Path

import pendulum
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG, Asset

"""
Exercise 3 solution: Event-driven scheduling with assets

`reporting_dag` was missing a `schedule` entirely, so it never ran.
Setting `schedule=[data_ready]` makes it schedule-on-asset: a new run
is queued whenever `processing_dag`'s `done` task updates the
`data_ready` asset via its `outlets`.

The three backfilled updates from before the fix do not produce reports:
a DAG only reacts to asset updates that happen while it is unpaused and
scheduled on that asset. Asset scheduling is about *new* data arriving,
not a replay of history; trigger the processing DAG (without a logical
date: a run dated after its end_date has no tasks) or clear one of its
runs to see it work.

BONUS: on Airflow 3.3 (what Conveyor runs) three quick processing runs
usually give *fewer* than three reporting runs. Asset events that arrive
while the reporting DAG is still waiting to be scheduled are folded into
one run; the run's triggering asset events list all of them. Airflow 3.4
changes this: a DAG scheduled on a single asset (or on assets combined
with `|`) gets one run per asset event. Either way, don't write a
consumer that assumes "one run per update".
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

data_ready = Asset(f"s3://bucket_name/{PROJECT}/solution_3/ingress/processed.csv")

# Processing DAG - produces the asset
processing_dag = DAG(
    dag_id=f"{PROJECT}_solution_3_processing_pipeline",
    description="Processes and stores data",
    default_args={"owner": "Processing Team"},
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 3, tz="Europe/Brussels"),
    catchup=True,  # a fixed window in the past: always the same 3 runs
)

with processing_dag:
    process = EmptyOperator(task_id="process_data")
    done = EmptyOperator(task_id="done", outlets=[data_ready])  # The task updates the asset
    process >> done

# Reporting DAG - scheduled to run when the asset is updated
reporting_dag = DAG(
    dag_id=f"{PROJECT}_solution_3_reporting_pipeline",
    description="Generates and sends reports",
    default_args={"owner": "Reporting Team"},
    schedule=[data_ready],  # runs whenever the asset is updated
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
)

with reporting_dag:
    report = EmptyOperator(task_id="generate_report")
    send = EmptyOperator(task_id="send_report")
    report >> send
