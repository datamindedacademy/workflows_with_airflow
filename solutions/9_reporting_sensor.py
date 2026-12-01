import datetime as dt

import pendulum
from airflow.sdk import DAG
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.providers.standard.sensors.external_task import ExternalTaskSensor

"""
Exercise 9 solution: Cross-DAG dependencies: sensors

Adds `execution_delta=dt.timedelta(hours=6)` to the sensor:
`reporting_dag`'s schedule ("0 6 * * *") starts its data interval 6
hours after `processing_dag`'s ("@daily", midnight), so without the
delta the sensor was looking for an upstream run that doesn't exist at
that logical date.
"""

processing_dag = DAG(
    dag_id="solution_9_processing_pipeline",
    description="Processes and stores data",
    default_args={"owner": "Processing Team"},
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 7, tz="Europe/Brussels"),
    catchup=True,  # a fixed window in the past: always the same 7 runs
)

reporting_dag = DAG(
    dag_id="solution_9_reporting_pipeline",
    description="Generates and sends reports",
    default_args={"owner": "Reporting Team"},
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 7, tz="Europe/Brussels"),
    catchup=True,  # a fixed window in the past: always the same 6 runs (06:00, Jan 1-6)
)

with processing_dag:
    process = EmptyOperator(task_id="process_data")
    done = EmptyOperator(task_id="done")
    process >> done

with reporting_dag:
    sensor = ExternalTaskSensor(
        task_id="processing_done",
        external_dag_id="solution_9_processing_pipeline",
        external_task_id="done",
        timeout=300,  # give up after 5 minutes instead of poking for 7 days
        execution_delta=dt.timedelta(hours=6),
    )

    report = EmptyOperator(task_id="generate_report")
    send = EmptyOperator(task_id="send_report")
    sensor >> report >> send
