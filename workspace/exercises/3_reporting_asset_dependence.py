from pathlib import Path

import pendulum
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG, Asset

"""
Exercise 3: Event-driven scheduling with assets

We've built a DAG that should create a report every time our data is
updated: it is meant to be scheduled on an Asset instead of on a clock.

You'll practice: event-driven, data-aware scheduling via
`Asset`/outlets -- a DAG that reacts to data becoming available, in
contrast to exercise 2's cron `schedule=`.

Unpause both DAGs. The processing DAG backfills three days, but no report
is ever made. Do you see what's wrong?

Hint: once you have fixed it, the backfilled updates are already in the
past. A DAG only reacts to asset updates that happen while it is
unpaused and scheduled on that asset, so trigger the processing DAG by
hand to see the report follow. Leave the logical date empty when you
trigger: the processing DAG has an end_date in the past, so a run dated
today gets no tasks at all. (Clearing one of the backfilled runs works
too.)

BONUS: once it works, trigger the processing DAG three times in quick
succession. How many reporting runs do you get, and why? (Look at the
triggering asset events of a reporting run.)

STRETCH: done early? Rebuild this pipeline with the @asset decorator in
3b_reporting_asset_decorator.py.
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

data_ready = Asset(f"s3://bucket_name/{PROJECT}/3/ingress/processed.csv")

# Processing DAG - produces the asset
processing_dag = DAG(
    dag_id=f"{PROJECT}_3_processing_pipeline",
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
    dag_id=f"{PROJECT}_3_reporting_pipeline",
    description="Generates and sends reports",
    default_args={"owner": "Reporting Team"},
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
)

with reporting_dag:
    report = EmptyOperator(task_id="generate_report")
    send = EmptyOperator(task_id="send_report")
    report >> send
