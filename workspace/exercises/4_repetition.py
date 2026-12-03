from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

"""
Exercise 4: DRY DAGs

This DAG contains a lot of repetitive, duplicated and ultimately boring
code. Can you simplify this DAG and make it more concise?

You'll practice: generating tasks and their dependencies
programmatically instead of copy-pasting each one.
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

with DAG(
    dag_id=f"{PROJECT}_4_repetitive_tasks",
    description="Many tasks in parallel",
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
        task_id="task_d", bash_command="echo 'task_d done'"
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
