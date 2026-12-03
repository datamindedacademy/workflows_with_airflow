"""
Exercise 7 solution: Trigger rules with retries & branching

`dummies[5]` (the branch rejoin point) gets
`trigger_rule=TriggerRule.ONE_SUCCESS` set explicitly, so it fires once
either branch succeeds instead of being skipped whenever the branch it
doesn't inherit from was skipped -- retries on `task2` don't change
this, since a trigger rule only cares about the final state of each
upstream task.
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
from airflow.sdk import DAG, TriggerRule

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
    dag_id=f"{PROJECT}_solution_7_ignoring_failure",
    description="Many tasks in parallel",
    default_args=default_args,
    schedule="@daily",
    catchup=True,
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 7, tz="Europe/Brussels"),
    max_active_runs=3,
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

    dummies[5].trigger_rule = TriggerRule.ONE_SUCCESS

    # Dummies[5] recombines the 2 branches. However, we don't want it skipped.
    [dummies[3], dummies[4]] >> dummies[5] >> dummies[6]
