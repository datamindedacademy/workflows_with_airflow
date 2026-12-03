from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG, TaskGroup, TriggerRule

"""
Exercise 6 solution (bonus): Trigger rules

Downstream work should only run once every upstream task has finished
AND at least one of them succeeded -- not when every upstream task failed.

Default: a single gate task with the built-in ALL_DONE_MIN_ONE_SUCCESS
trigger rule does exactly that.

Alternative: `at_least_one_success` composes the same behaviour from basic
trigger rules (an ALL_DONE gate and a ONE_SUCCESS gate feeding into an
ALL_SUCCESS task). Use this pattern when no built-in rule matches the
condition you need.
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


def at_least_one_success_gate(task_id):
    return EmptyOperator(
        task_id=task_id, trigger_rule=TriggerRule.ALL_DONE_MIN_ONE_SUCCESS
    )


def at_least_one_success(group_id):
    """Alternative: build the same condition out of basic trigger rules."""
    with TaskGroup(group_id=group_id) as tg:
        all_done = EmptyOperator(
            task_id="all_done", trigger_rule=TriggerRule.ALL_DONE
        )
        one_success = EmptyOperator(
            task_id="one_success", trigger_rule=TriggerRule.ONE_SUCCESS
        )
        both_done = EmptyOperator(
            task_id="both_done", trigger_rule=TriggerRule.ALL_SUCCESS
        )
        [all_done, one_success] >> both_done
    return tg


with DAG(
    dag_id=f"{PROJECT}_solution_6_failing_tasks_bonus",
    description="failing tasks",
    default_args={"owner": "Airflow"},
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 7, tz="Europe/Brussels"),
    catchup=True,  # a fixed window in the past: always the same 7 runs
):
    left = [create_task(x) for x in "abc"]
    left.append(failing_task("d"))
    right = [create_task(x) for x in "efgh"]

    left >> at_least_one_success_gate("at_least_one_success") >> right
    # Alternative, composing the condition from basic trigger rules:
    # left >> at_least_one_success("at_least_one_success") >> right
