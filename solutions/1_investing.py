from pathlib import Path

import pendulum
from airflow.sdk import DAG
from conveyor.operators import ConveyorContainerOperatorV2

"""
Exercise 1 solution: Top-level code cost

The DAG called load_data()/run_analysis()/store_results() directly at
the top level, so every parse -- by the DAG processor, and by Conveyor's
DAG validation during `conveyor build` -- re-ran the full download, the
sleep and the analysis. On Conveyor it fails even earlier: the
top-level `import pandas` breaks, because Airflow's image does not ship
your libraries.

The fix moves the work out of the DAG file into src/investing.py. The
project's Dockerfile packages it with pandas and requests, and
ConveyorContainerOperatorV2 runs it as a container when the task runs.
The DAG file is left with what it should contain: the *description* of
the work. It parses in milliseconds.

`image` is not set, so the operator uses the image `conveyor build`
built for this project. The results are printed to the container log:
in the Conveyor UI, open the task execution of your run. (Tasks do not
share a disk on Conveyor; a real job would write to object storage.)
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

with DAG(
    dag_id=f"{PROJECT}_solution_1_investment_analysis",
    description="Analyze investment data",
    default_args={"owner": "Airflow"},
    schedule="@once",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    catchup=False,
):
    # No pipeline code is executed during DAG parsing
    ConveyorContainerOperatorV2(
        task_id="analyze_investment_data",
        arguments=["investing.py", "--run-date", "{{ ds }}"],
        instance_type="mx.medium",  # pandas on 2M rows needs a few GB of memory
    )
