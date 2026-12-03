from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG, cross_downstream

"""
Exercise 4 solution: DRY DAGs

Replaces the 8 hand-written BashOperators and 16 explicit `>>` edges
with a `create_task()` helper plus either an EmptyOperator join or
`cross_downstream()`, so adding or removing a task no longer means
editing every downstream/upstream pair by hand.
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name


def create_task(idx):
    return BashOperator(
        task_id=f"task_{idx}", bash_command=f"echo 'task_{idx} done'"
    )


with DAG(
    dag_id=f"{PROJECT}_solution_4_parallel_tasks",
    description="Many tasks in parallel",
    default_args={"owner": "Airflow"},
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 7, tz="Europe/Brussels"),
    catchup=True,  # a fixed window in the past: always the same 7 runs
):
    left = [create_task(x) for x in "abcd"]
    right = [create_task(x) for x in "efgh"]

    use_dummy = True
    if use_dummy:
        left >> EmptyOperator(task_id="join") >> right
    else:
        cross_downstream(from_tasks=left, to_tasks=right)
