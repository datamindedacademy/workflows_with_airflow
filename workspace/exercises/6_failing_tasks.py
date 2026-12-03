from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

"""
Exercise 6: Trigger rules

Can you modify this DAG in such a way that downstream tasks (e, f, g, h)
will still start, even when the upstream task 'd' failed?

You'll practice: the default `ALL_SUCCESS` trigger rule, and how rules
like `ALL_DONE`/`ONE_SUCCESS` let downstream work survive an upstream
failure.

BONUS: Can you make it so that downstream tasks will only run if at
least one upstream task has succeeded, but not if all upstream tasks
failed?
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

with DAG(
    dag_id=f"{PROJECT}_6_failing_tasks",
    description="failing tasks",
    default_args={"owner": "Airflow"},
    schedule="@daily",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    end_date=pendulum.datetime(2026, 1, 7, tz="Europe/Brussels"),
    catchup=True,  # a fixed window in the past: always the same 7 runs
):
    task_a = BashOperator(
        task_id="task_a", bash_command="echo 'task_a done'"
    )

    task_b = BashOperator(
        task_id="task_b", bash_command="echo 'task_b done'"
    )

    task_c = BashOperator(
        task_id="task_c", bash_command="echo 'task_c done'"
    )

    task_d = BashOperator(
        task_id="task_d", bash_command="echo 'task_d failed'; exit -1"
    )

    task_e = BashOperator(
        task_id="task_e", bash_command="echo 'task_e done'"
    )

    task_f = BashOperator(
        task_id="task_f", bash_command="echo 'task_f done'"
    )

    task_g = BashOperator(
        task_id="task_g", bash_command="echo 'task_g done'"
    )

    task_h = BashOperator(
        task_id="task_h", bash_command="echo 'task_h done'"
    )

    task_a >> task_e
    task_a >> task_f
    task_a >> task_g
    task_a >> task_h

    task_b >> task_e
    task_b >> task_f
    task_b >> task_g
    task_b >> task_h

    task_c >> task_e
    task_c >> task_f
    task_c >> task_g
    task_c >> task_h

    task_d >> task_e
    task_d >> task_f
    task_d >> task_g
    task_d >> task_h
