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
1. @asset(uri=..., schedule=...) on a function. The function name becomes
   the asset name and the DAG id. `self` inside it is the asset itself.
2. schedule="@daily" for the producer; schedule=<the other asset> for the
   consumer, which then runs every time the producer succeeds.
3. A parameter named after another asset receives that asset (an inlet),
   so the consumer can read e.g. processed_data.uri.

Deploy the file, unpause both DAGs, trigger `processed_data` by hand and
watch `daily_report` start by itself. Then open the Assets view.

Questions to answer for yourself:
- Exercise 3 had two tasks per DAG (process_data >> done, and
  generate_report >> send_report). Where did they go?
- When would you keep the classic DAG with `outlets=` instead?
"""
from airflow.sdk import asset


# TODO: make this an @asset with uri="s3://bucket_name/ingress/processed.csv"
# that is rebuilt daily. Print where the data is written (self.uri).
def processed_data(self):
    raise NotImplementedError("TODO: process and store the data")


# TODO: make this an @asset with uri="s3://bucket_name/reports/daily_report.pdf"
# that is rebuilt whenever processed_data is updated. Add a parameter that
# receives processed_data, and print which file the report is based on.
def daily_report(self):
    raise NotImplementedError("TODO: generate and send the report")
