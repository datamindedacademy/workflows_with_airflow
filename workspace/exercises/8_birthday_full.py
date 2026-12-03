from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG
from pendulum import datetime

"""
Exercise 8: Templating with Jinja

Extend your result from exercise 2 to also print your age.

You'll practice: Jinja-templated fields, and using `data_interval_end`
-- the DAG's logical run time, not wall-clock "now" -- inside a
template. Exercise 5 showed what goes wrong when a task asks the
clock instead; here you put the run's own date into a template.
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name


MY_NAME = "Barack Obama"
MY_BIRTHDAY = datetime(year=1961, month=8, day=4, tz="Pacific/Honolulu")


def years_today():
    """Returns how old you are at this moment"""
    return 0  # TODO: create a working implementation


with DAG(
    dag_id=f"{PROJECT}_8_happy_birthday_v2",
    description="Wishes you a happy birthday",
    default_args={"owner": "Airflow"},
    schedule="0 0 4 8 *",
    start_date=MY_BIRTHDAY,
    catchup=False,
):
    birthday_greeting = BashOperator(
        task_id="send_wishes",
        bash_command=(
            f"echo 'Happy birthday, {MY_NAME}! "
            f"You are {years_today()} years old today!'"
        ),
    )
