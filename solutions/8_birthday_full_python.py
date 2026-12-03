from pathlib import Path

from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG
from dateutil.relativedelta import relativedelta
from pendulum import datetime

"""
Exercise 8 solution (pure Python variant): Templating with Jinja

Instead of a Jinja template string, this version requests `dag` and
`data_interval_end` as parameters on the callable -- Airflow injects
them automatically because a PythonOperator resolves any parameter name
that matches a context key -- and computes the age directly in Python
using `dateutil.relativedelta`.

Airflow passes `data_interval_end` in UTC, so it is converted to the
DAG's own timezone first: otherwise a birthday celebrated late in the
evening could be counted on the wrong day.
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name


MY_NAME = "Barack Obama"
MY_BIRTHDAY = datetime(year=1961, month=8, day=4, tz="Pacific/Honolulu")


def years_today(name, dag, data_interval_end):
    """Prints how old you are at this moment"""
    run_date = data_interval_end.in_timezone(dag.timezone)
    years = relativedelta(run_date, dag.start_date).years
    print(f"Congratulations {name}, you are {years} years old today!")
    return "Done!"


with DAG(
    dag_id=f"{PROJECT}_solution_8_happy_birthday_python_v3",
    description="Wishes you a happy birthday",
    default_args={"owner": "Airflow"},
    schedule="0 0 4 8 *",
    start_date=MY_BIRTHDAY,
    catchup=False,
):
    birthday_greeting = PythonOperator(
        task_id="send_wishes",
        python_callable=years_today,
        op_args=[MY_NAME],
    )
