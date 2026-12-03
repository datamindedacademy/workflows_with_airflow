"""
Exercise 3b (stretch): the same pipeline, written asset-first

In exercise 3 you wrote two DAGs and connected them through an Asset:
the processing DAG's `done` task listed the asset in its `outlets`, and
the reporting DAG used `schedule=[data_ready]`.

Airflow 3 can turn this around: instead of describing *tasks* that
happen to update data, you describe the *data* and how to build it. An
`@asset`-decorated function is a complete DAG with a single task, named
after the function, that updates the asset when it succeeds.

Your task: rebuild exercise 3 with two `@asset` functions below.

You'll practice: the `@asset` decorator, asset-to-asset scheduling, and
comparing asset-first with task-first pipelines.

Concepts you'll need:
1. @asset(name=..., uri=..., schedule=...) on a function. The name
   becomes the asset name and the DAG id; it defaults to the function
   name. Everyone shares one Airflow, and asset names must be unique, so
   use name=f"{PROJECT}_3b_processed_data". `self` inside it is the asset
   itself.
2. schedule="@daily" for the producer; schedule=<the other asset> for the
   consumer, which then runs every time the producer succeeds.
3. The consumer can read the producer's URI through the decorated object
   itself: processed_data.uri. (Airflow can also pass an upstream asset in
   as a parameter, but it matches parameters to asset names, and your
   prefixed name is not a valid Python parameter name.)

Deploy, unpause both DAGs, trigger `<project>_3b_processed_data` by hand
and watch `<project>_3b_daily_report` start by itself. Then open the Assets
view.

Questions to answer for yourself:
- Exercise 3 had two tasks per DAG (process_data >> done, and
  generate_report >> send_report). Where did they go?
- When would you keep the classic DAG with `outlets=` instead?
"""

from pathlib import Path

from airflow.sdk import asset

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name


# TODO: make this an @asset with name=f"{PROJECT}_3b_processed_data",
# uri=f"s3://bucket_name/{PROJECT}/3b/ingress/processed.csv"
# that is rebuilt daily. Print where the data is written (self.uri).
def processed_data(self):
    raise NotImplementedError("TODO: process and store the data")


# TODO: make this an @asset with name=f"{PROJECT}_3b_daily_report",
# uri=f"s3://bucket_name/{PROJECT}/3b/reports/daily_report.pdf"
# that is rebuilt whenever processed_data is updated. Print which file the
# report is based on (processed_data.uri).
def daily_report(self):
    raise NotImplementedError("TODO: generate and send the report")
