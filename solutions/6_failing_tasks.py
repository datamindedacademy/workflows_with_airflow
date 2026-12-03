from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG, TriggerRule, cross_downstream

"""
Exercise 6 solution: Trigger rules

An EmptyOperator "join" task with `trigger_rule=TriggerRule.ALL_DONE`
sits between the upstream tasks and e-h, so a failure in `task_d` no
longer blocks the whole right-hand side -- `ALL_DONE` fires regardless
of whether upstream tasks succeeded or failed.
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name


def create_task(idx, trigger_rule=TriggerRule.ALL_SUCCESS):
    return BashOperator(
        task_id=f"task_{idx}",
        bash_command=f"echo 'task_{idx} done'",
        trigger_rule=trigger_rule,
    )


def failing_task(idx):
    return BashOperator(
        task_id=f"task_{idx}",
        bash_command=f"echo 'task_{idx} failed'; exit -1",
    )


with DAG(
    dag_id=f"{PROJECT}_solution_6_failing_tasks",
    description="failing tasks",
    default_args={"owner": "Airflow"},
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 7, tz="Europe/Brussels"),
    catchup=True,  # a fixed window in the past: always the same 7 runs
):
    left = [create_task(x) for x in "abc"]
    left.append(failing_task("d"))

    use_dummy = True
    if use_dummy:
        dummy = EmptyOperator(
            task_id="join",
            trigger_rule=TriggerRule.ALL_DONE,
        )
        right = [create_task(x) for x in "efgh"]
        left >> dummy >> right
    else:
        right = [create_task(x, trigger_rule=TriggerRule.ALL_DONE) for x in "efgh"]
        cross_downstream(from_tasks=left, to_tasks=right)
