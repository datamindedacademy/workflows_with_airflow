from pathlib import Path

import pandas as pd
import pendulum
from airflow.sdk import DAG

"""
Exercise 1: Top-level code cost

Copy this DAG to dags/ and run `conveyor build`. It doesn't get far:
read the error. (If an import error does make it to Airflow, it is
listed at the top of the DAGs view in the UI.)

Airflow does not run a DAG file once: the DAG processor re-imports it
every time it parses the folder, and Conveyor imports it once more to
validate your DAGs during `conveyor build`. Everything at the top level
of the file runs on every parse, on the Airflow side of the platform.

You'll practice: understanding DAG-file parsing cost, why heavy work at
import time hurts, and where task code should run on Conveyor.

Can you figure out what goes wrong, and how to fix it? Even with the
import fixed, what would this file cost on every parse?

Hint: on Conveyor, Airflow only orchestrates. Its image ships Airflow
and a fixed set of providers, not your libraries (pandas, ...). Code
with its own dependencies goes in a container image built from your
project's Dockerfile (see workspace/Dockerfile and workspace/src/), and
runs as a task with ConveyorContainerOperatorV2:

    from conveyor.operators import ConveyorContainerOperatorV2
"""

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name


def load_data():
    from io import BytesIO
    from zipfile import ZipFile

    import requests

    investment_link = "https://eforexcel.com/wp/wp-content/uploads/2021/09/2000000-HRA-Records.zip"

    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.14; rv:66.0) Gecko/20100101 Firefox/66.0"
    }
    response = requests.get(
        investment_link, stream=True, verify=False, headers=headers
    )
    with ZipFile(BytesIO(response.content)) as myzip:
        with myzip.open(myzip.namelist()[0]) as myfile:
            df = pd.read_csv(myfile)
    return df


def run_analysis(df):
    # < Insert hard data science problem here >
    import time

    time.sleep(10)
    return df.count()


def store_results(df):
    print(df.to_string())


with DAG(
    dag_id=f"{PROJECT}_1_investment_analysis",
    description="Analyze investment data",
    default_args={"owner": "Airflow"},
    schedule="@once",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    catchup=False,
):
    df_investment = load_data()
    results = run_analysis(df_investment)
    store_results(results)
