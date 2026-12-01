"""
Exercise 9b solution: the same pipeline, written asset-first

Two decorated functions replace two DAGs, four tasks, an Asset object and
an outlets/schedule pair. Airflow creates one DAG per asset, named after
the function by default (the dag_id= here only keeps the solution apart
from your own version), and `daily_report` is scheduled on
`processed_data` simply by passing it as the schedule.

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
from airflow.sdk import asset


@asset(
    uri="s3://bucket_name/ingress/processed.csv",
    schedule="@daily",
    dag_id="solution_9b_processed_data",  # only so it can sit next to your version
)
def processed_data(self):
    print(f"Processing data and storing it at {self.uri}")


@asset(
    uri="s3://bucket_name/reports/daily_report.pdf",
    schedule=processed_data,
    dag_id="solution_9b_daily_report",
)
def daily_report(self, processed_data):
    print(f"Generating {self.uri} from {processed_data.uri}")
    print("Sending the report")
