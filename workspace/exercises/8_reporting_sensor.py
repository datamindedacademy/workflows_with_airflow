import pendulum
from airflow.sdk import DAG
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.providers.standard.sensors.external_task import ExternalTaskSensor

"""
Exercise 8: Cross-DAG dependencies: sensors

We've built a DAG to create a report at 6 AM, based on data generated at
midnight. A sensor is used to check that the data processing was
successful (we don't want to generate a report on incomplete data).

You'll practice: `ExternalTaskSensor`, and why two DAGs' schedules and
start_dates need to line up for the sensor to ever find the run it's
waiting for -- the same schedule-alignment idea from exercise 5, now
applied across two DAGs instead of one.

However, the sensor is not working correctly. Do you see what's wrong?
"""

processing_dag = DAG(
    dag_id="8_processing_pipeline",
    description="Processes and stores data",
    default_args={"owner": "Processing Team"},
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 3, 1, tz="Europe/Brussels"),
)

reporting_dag = DAG(
    dag_id="8_reporting_pipeline",
    description="Generates and sends reports",
    default_args={"owner": "Reporting Team"},
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2025, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 3, 1, tz="Europe/Brussels"),
)

with processing_dag:
    process = EmptyOperator(task_id="process_data")
    done = EmptyOperator(task_id="done")
    process >> done

with reporting_dag:
    sensor = ExternalTaskSensor(
        task_id="8_processing_done",
        external_dag_id="8_processing_pipeline",
        external_task_id="done",
    )

    report = EmptyOperator(task_id="generate_report")
    send = EmptyOperator(task_id="send_report")
    sensor >> report >> send
