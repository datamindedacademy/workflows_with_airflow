"""
Exercise 7: Trigger rules with retries & branching

Some operators, like the BranchPythonOperator, allow you to skip tasks.
Often, you will want to do something after this branch, regardless of
whether or not the step has been skipped. To do so, the task that
depends on the skipped task and the non-skipped task will need to wait
for one of them to be successfully finished.

You'll practice: building on exercise 6's trigger rules, now combined
with retries and a random branch, so you also see how a task's retry
attempts interact with the trigger rule of whatever comes after it.

Reading retries in the UI: as soon as an attempt fails, the task goes
to "up_for_retry" and the grid already shows the *next* try number. The
failed attempt and its log are under the previous try. Inside the task
nothing changes: `ti.try_number` is 1 on the first attempt, 2 on the
second.
"""

import datetime as dt
import random
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.providers.standard.operators.python import (
    BranchPythonOperator,
    PythonOperator,
)
from airflow.sdk import DAG

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

default_args = {
    "owner": "Airflow",
    "retries": 3,
    "retry_delay": dt.timedelta(minutes=1),
}


def fail_on_odd_try(ti):
    print("ti:", ti)
    try_number = ti.try_number
    if try_number % 2 == 1:
        raise Exception(f"Failing on odd try number: {try_number}")


def split():
    index = 1 + int(random.random() > .5)
    return dummies[index].task_id


with DAG(
    dag_id=f"{PROJECT}_7_ignoring_failure",
    description="Many tasks in parallel",
    default_args=default_args,
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 7, tz="Europe/Brussels"),
    max_active_runs=3,
    catchup=True
):
    dummies = [
        PythonOperator(task_id="task2", python_callable=fail_on_odd_try) if n == 2
        else EmptyOperator(task_id=f"task{n}")
        for n in range(7)
    ]

    branch = BranchPythonOperator(
        task_id="branch_at_random",
        python_callable=split,
    )

    dummies[0] >> branch >> [dummies[1], dummies[2]]

    dummies[1] >> dummies[3]
    dummies[2] >> dummies[4]

    # Dummies[5] recombines the 2 branches. However, we don't want it skipped.
    [dummies[3], dummies[4]] >> dummies[5] >> dummies[6]
