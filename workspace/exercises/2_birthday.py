from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

"""
Exercise 2: Scheduling basics

Create a DAG which will run on your birthday to congratulate you.

You'll practice: `schedule` presets vs. cron expressions, aligning
`start_date` with the schedule, and `catchup=False`.
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

MY_NAME = ...
# Timezone-aware, e.g. pendulum.datetime(1990, 5, 17, tz="Europe/Brussels")
MY_BIRTHDAY = pendulum.datetime(...)

with DAG(
    dag_id=f"{PROJECT}_2_happy_birthday_v1",
    description="Wishes you a happy birthday",
    default_args={"owner": "Airflow"},
    schedule="@yearly",
    start_date=...,
    catchup=False
):
    birthday_greeting = BashOperator(
        task_id="send_wishes",
        bash_command=f"echo 'Happy birthday, {MY_NAME}!'",
    )
