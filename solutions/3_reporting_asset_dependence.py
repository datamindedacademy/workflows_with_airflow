import pendulum
from airflow.sdk import Asset, DAG
from airflow.providers.standard.operators.empty import EmptyOperator

"""
Exercise 3 solution: Event-driven scheduling with assets

`reporting_dag` was missing a `schedule` entirely, so it never ran.
Setting `schedule=[data_ready]` makes it schedule-on-asset: a new run
is queued whenever `processing_dag`'s `done` task updates the
`data_ready` asset via its `outlets`.

The three backfilled updates from before the fix do not produce reports:
a DAG only reacts to asset updates that happen while it is unpaused and
scheduled on that asset. Asset scheduling is about *new* data arriving,
not a replay of history; trigger the processing DAG to see it work.

BONUS: three processing runs give three reporting runs. Since Airflow
3.4 a DAG scheduled on a single asset (or on assets combined with `|`)
gets one run per asset event. Before 3.4, events that arrived while the
reporting DAG was waiting were folded into one run, and you would
often have seen fewer. `schedule=[a, b]` and `a & b` still wait for
every asset and batch the events; to get the old behaviour back
everywhere, set `[scheduler] batch_asset_events = True`.
"""

data_ready = Asset("s3://bucket_name/ingress/processed.csv")

# Processing DAG - produces the asset
processing_dag = DAG(
    dag_id="solution_3_processing_pipeline",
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
    dag_id="solution_3_reporting_pipeline",
    description="Generates and sends reports",
    default_args={"owner": "Reporting Team"},
    schedule=[data_ready],  # runs whenever the asset is updated
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
)

with reporting_dag:
    report = EmptyOperator(task_id="generate_report")
    send = EmptyOperator(task_id="send_report")
    report >> send
