import pandas as pd
import pendulum
from airflow.sdk import DAG

"""
Exercise 1: Top-level code cost

This DAG seems to take a long time to load. (Have a look at the DAG
processor logs if you're unsure about this: run `docker compose logs -f
airflow-dag-processor`. In Airflow 3 the DAG processor, not the
scheduler, is the component that parses your DAG files.)

You'll practice: understanding DAG-file parsing cost, and why heavy work
at import time slows down the DAG processor.

When the pipeline does run, it writes its result to
/opt/airflow/data/investment.csv, which shows up in VS Code as
workspace/mount/data/investment.csv.

Can you figure out why, and how to fix it?
"""

dag = DAG(
    dag_id="1_investment_analysis",
    description="Analyze investment data",
    default_args={"owner": "Airflow"},
    schedule="@once",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    catchup=False,
)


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
    # /opt/airflow/data is mounted from workspace/mount/data
    df.to_csv("/opt/airflow/data/investment.csv")


with dag:
    df_investment = load_data()
    results = run_analysis(df_investment)
    store_results(results)
