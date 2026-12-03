from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.providers.standard.operators.smooth import SmoothOperator
from airflow.sdk import DAG

"""
Exercise 0: Your first DAG

Test your first Airflow Deployment!

You'll practice: the DAG object, operators, task dependencies, and
deploying a DAG file.

Copy this file to workspace/dags/ and deploy your Conveyor project from
the workspace folder:

    conveyor build && conveyor deploy --env $CONVEYOR_ENV --wait

Then open your environment's Airflow UI from the Conveyor UI, look for
the DAG prefixed with your project name, unpause it and trigger it.

"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

# Default DAG arguments
default_args = {
    'owner': 'dataminded',
    'depends_on_past': False,
    'start_date': pendulum.datetime(2026, 1, 1, tz='Europe/Brussels'),
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# Define DAG
with DAG(
    dag_id=f"{PROJECT}_0_hello_airflow",
    dag_display_name='🤖 Hello Airflow 🚀',
    default_args=default_args,
    description='A DAG demonstrating the use of SmoothOperator',
    schedule=timedelta(days=1),  # Adjust as needed
    catchup=False,
) as dag:

    start = EmptyOperator(task_id='start')

    smooth_task = SmoothOperator(
        task_id='run_smooth_operator',
    )

    end = EmptyOperator(task_id='end')

    # Task dependencies
    start >> smooth_task >> end
