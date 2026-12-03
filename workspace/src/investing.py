"""Investment analysis, run as a container task (exercise 1 solution).

This is the code that used to sit at the top level of the DAG file. Here
it only runs when Airflow starts the task, inside the image built from
workspace/Dockerfile, which is where pandas and requests are installed.
"""

import argparse
import time
from io import BytesIO
from zipfile import ZipFile

import pandas as pd
import requests

INVESTMENT_LINK = "https://eforexcel.com/wp/wp-content/uploads/2021/09/2000000-HRA-Records.zip"


def load_data() -> pd.DataFrame:
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.14; rv:66.0) Gecko/20100101 Firefox/66.0"
    }
    response = requests.get(INVESTMENT_LINK, headers=headers, timeout=300)
    response.raise_for_status()
    with ZipFile(BytesIO(response.content)) as myzip, myzip.open(myzip.namelist()[0]) as myfile:
        return pd.read_csv(myfile)


def run_analysis(df: pd.DataFrame) -> pd.Series:
    # < Insert hard data science problem here >
    time.sleep(10)
    return df.count()


def store_results(results: pd.Series, run_date: str) -> None:
    # There is no shared disk between tasks on Conveyor: a real job would
    # write to object storage (S3, ADLS, ...). Here we print to the
    # container log, which you can read in the Conveyor UI.
    print(f"Investment analysis for {run_date}:")
    print(results.to_string())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-date", required=True)
    args = parser.parse_args()
    store_results(run_analysis(load_data()), args.run_date)


if __name__ == "__main__":
    main()
