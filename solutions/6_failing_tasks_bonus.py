import pendulum
from airflow.sdk import DAG, TaskGroup, TriggerRule
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.empty import EmptyOperator

"""
Exercise 6 solution (bonus): Trigger rules

Extends the base fix with an `at_least_one_success` TaskGroup: an
ALL_DONE gate and a ONE_SUCCESS gate both feed into a final ALL_SUCCESS
task, so downstream work only runs when at least one upstream task
succeeded -- not when every upstream task failed.
"""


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


def at_least_one_success(group_id):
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
    dag_id="solution_6_failing_tasks_bonus",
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

    left >> at_least_one_success("at_least_one_success") >> right
