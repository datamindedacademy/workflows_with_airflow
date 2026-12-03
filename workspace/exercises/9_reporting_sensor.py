from pathlib import Path

import pendulum
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.providers.standard.sensors.external_task import ExternalTaskSensor
from airflow.sdk import DAG

"""
Exercise 9: Cross-DAG dependencies: sensors

We've built a DAG to create a report at 6 AM, based on data generated at
midnight. A sensor is used to check that the data processing was
successful (we don't want to generate a report on incomplete data).

You'll practice: `ExternalTaskSensor`, and why two DAGs' schedules and
start_dates need to line up for the sensor to ever find the run it's
waiting for -- the same schedule-alignment idea from exercise 5, now
applied across two DAGs instead of one.

However, the sensor is not working correctly. Do you see what's wrong?
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

processing_dag = DAG(
    dag_id=f"{PROJECT}_9_processing_pipeline",
    description="Processes and stores data",
    default_args={"owner": "Processing Team"},
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 7, tz="Europe/Brussels"),
    catchup=True,  # a fixed window in the past: always the same 7 runs
)

reporting_dag = DAG(
    dag_id=f"{PROJECT}_9_reporting_pipeline",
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
        external_dag_id=f"{PROJECT}_9_processing_pipeline",
        external_task_id="done",
        timeout=300,  # give up after 5 minutes instead of poking for 7 days
    )

    report = EmptyOperator(task_id="generate_report")
    send = EmptyOperator(task_id="send_report")
    sensor >> report >> send
