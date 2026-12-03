"""
Exercise 3b solution: the same pipeline, written asset-first

Two decorated functions replace two DAGs, four tasks, an Asset object and
an outlets/schedule pair. Airflow creates one DAG per asset, named after
the asset, and `daily_report` is scheduled on `processed_data` simply by
passing it as the schedule.

On a shared Airflow (one per Conveyor environment) asset names must be
unique across everyone's DAGs, so each asset gets `name=` with your
project prefix. That name is also the DAG id. Because an inlet parameter
is matched by asset *name*, `def daily_report(self, processed_data)`
would now look for an asset literally called "processed_data"; the
report reads the upstream asset through the module-level object
instead.

The answers
- Each @asset is exactly one task. The extra steps (`done`, `send_report`)
  either become part of the function body, as here, or disappear: `done`
  only existed to carry the outlet, and now the asset itself is the
  outlet.
- Keep a classic DAG with outlets when the work really is several tasks
  (with their own retries, trigger rules or branching), or when one DAG
  updates several assets. For one task that produces several assets,
  there is also @asset.multi(outlets=[...]).

Asset-first suits pipelines where the question is "is this table fresh?"
rather than "did this job run?". The Assets view then shows lineage
(processed_data -> daily_report) without you drawing it.
"""

from pathlib import Path

from airflow.sdk import asset

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name


@asset(
    name=f"{PROJECT}_solution_3b_processed_data",  # also the DAG id
    uri=f"s3://bucket_name/{PROJECT}/solution_3b/ingress/processed.csv",
    schedule="@daily",
)
def processed_data(self):
    print(f"Processing data and storing it at {self.uri}")


@asset(
    name=f"{PROJECT}_solution_3b_daily_report",
    uri=f"s3://bucket_name/{PROJECT}/solution_3b/reports/daily_report.pdf",
    schedule=processed_data,
)
def daily_report(self):
    print(f"Generating {self.uri} from {processed_data.uri}")
    print("Sending the report")
