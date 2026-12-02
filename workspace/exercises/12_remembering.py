"""
Exercise 12 (extra): How Airflow remembers

This exercise goes beyond the slides. It uses two features that are new
in Airflow 3.3: the task state store and the asset state store. Together
with XCom, they give you three kinds of memory:

    XCom                between tasks, within one DAG run
    task_state_store    within one task, across its retries in one run
    asset_state_store   on an asset, across all runs of every DAG using it

Both DAGs below forget something they should remember. Trigger each one
by hand (they have no schedule) and look at the files they write in
workspace/mount/data in VS Code.

Part A: 12_report_job
    The task submits an expensive job to an external system, then loses
    its connection on the first try. The retry submits the job *again*.
    Trigger the DAG, wait for the retry, and open
    workspace/mount/data/12_jobs_submitted.log: two jobs for one run.
    Fix it so a retry reattaches to the job it already submitted.
    Hint: a PythonOperator callable receives the store when it has a
    parameter named `task_state_store`. It has .get(key, default) and
    .set(key, value).

Part B: 12_incremental_orders
    Every run loads all of today's orders again, so
    workspace/mount/data/12_orders_loaded.csv fills up with duplicates.
    Trigger the DAG a few times, a minute apart, and watch it grow.
    Fix it so each run only loads orders it has not loaded before.
    Hint: remember a watermark (the newest order time you loaded) with
    the asset state store. A task can only use an asset's state store
    if the asset is one of its inlets or outlets; the callable receives
    it as a parameter named `asset_state_store`, and
    asset_state_store[ORDERS] has .get() and .set().

Before you open the solution, answer for yourself:
    1. Why can't XCom solve part A or part B?
    2. Why is task_state_store the wrong tool for part B?
"""
import uuid
from datetime import timedelta

import pendulum
from airflow.sdk import DAG, Asset
from airflow.providers.standard.operators.python import PythonOperator

DATA = "/opt/airflow/data"  # mounted from workspace/mount/data
ORDERS = Asset(name="orders", uri="file:///opt/airflow/data/12_orders_loaded.csv")


# --- A pretend external job system -----------------------------------------
def submit_job(run_id):
    """Start an expensive job. Every call costs money: check the log."""
    job_id = f"job-{uuid.uuid4().hex[:8]}"
    with open(f"{DATA}/12_jobs_submitted.log", "a") as log:
        log.write(f"{pendulum.now('UTC').to_iso8601_string()} {run_id} {job_id}\n")
    print(f"Submitted {job_id}")
    return job_id


def wait_for_job(job_id):
    print(f"Job {job_id} finished")


# --- A pretend order source: one new order every minute ----------------------
def fetch_orders(since, until):
    """Return the orders placed after `since`, up to and including `until`."""
    first = int(since.timestamp() // 60) + 1
    last = int(until.timestamp() // 60)
    return [
        {"order_id": n, "placed_at": pendulum.from_timestamp(n * 60), "amount": n * 37 % 100 + 1}
        for n in range(first, last + 1)
    ]


# --- Part A ---------------------------------------------------------------
def run_report_job(ti, run_id):
    job_id = submit_job(run_id)
    if ti.try_number == 1:
        raise ConnectionError(f"Lost the connection to {job_id} -- it is still running")
    wait_for_job(job_id)


# --- Part B ---------------------------------------------------------------
def load_orders():
    now = pendulum.now("UTC")
    orders = fetch_orders(since=now.start_of("day"), until=now)  # everything since midnight
    with open(f"{DATA}/12_orders_loaded.csv", "a") as out:
        for o in orders:
            out.write(f"{o['order_id']},{o['placed_at'].to_iso8601_string()},{o['amount']}\n")
    print(f"Loaded {len(orders)} orders")


with DAG(
    dag_id="12_report_job",
    description="Submits an expensive report job",
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    tags=["exercise", "state"],
):
    PythonOperator(
        task_id="run_report_job",
        python_callable=run_report_job,
        retries=2,
        retry_delay=timedelta(seconds=10),
    )

with DAG(
    dag_id="12_incremental_orders",
    description="Loads new orders from the shop",
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    tags=["exercise", "state"],
):
    PythonOperator(
        task_id="load_orders",
        python_callable=load_orders,
        outlets=[ORDERS],
    )
