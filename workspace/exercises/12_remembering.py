"""
Exercise 12 (extra): How Airflow remembers

This exercise goes beyond the slides. It uses two features that are new
in Airflow 3.3 (the version Conveyor runs): the task state store and the asset state store. Together
with XCom, they give you three kinds of memory:

    XCom                between tasks, within one DAG run
    task_state_store    within one task, across its retries in one run
    asset_state_store   on an asset, across all runs of every DAG using it

Both DAGs below forget something they should remember. Trigger each one
by hand (they have no schedule) and read their task logs in the Airflow
UI: every try of a task has its own log.

Part A: <project>_12_report_job
    The task submits an expensive job to an external system, then loses
    its connection on the first try. The retry submits the job *again*.
    Trigger the DAG, wait for the retry, and compare the logs of try 1
    and try 2: each says SUBMITTED, with a different job id. Two paid
    jobs for one run.
    Fix it so a retry reattaches to the job it already submitted.
    Hint: a PythonOperator callable receives the store when it has a
    parameter named `task_state_store`. It has .get(key, default) and
    .set(key, value).

Part B: <project>_12_incremental_orders
    Every run loads all of today's orders again: the WROTE line in the
    log of each run starts at the same order id, so the warehouse fills
    up with duplicates. Trigger the DAG a few times, a minute apart, and
    compare the logs.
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
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.python import PythonOperator
from airflow.sdk import DAG, Asset

# Conveyor deploys this file to dags/<your-project-name>/. Prefixing DAG ids
# (and asset URIs) with that folder name keeps your DAGs apart from other
# participants' DAGs in the shared Airflow.
PROJECT = Path(__file__).parent.name

# Asset names must be unique in the shared Airflow, hence the prefix.
ORDERS = Asset(name=f"{PROJECT}_12_orders", uri=f"s3://bucket_name/{PROJECT}/12/orders/")


# --- A pretend external job system -----------------------------------------
def submit_job(run_id):
    """Start an expensive job. Every call costs money: check the task logs."""
    job_id = f"job-{uuid.uuid4().hex[:8]}"
    print(f"SUBMITTED {job_id} for {run_id} (this costs money!)")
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


def write_to_warehouse(orders):
    """Pretend to append the orders to a warehouse table."""
    if orders:
        print(f"WROTE order ids {orders[0]['order_id']}..{orders[-1]['order_id']} ({len(orders)} rows)")
    else:
        print("WROTE nothing: no new orders")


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
    write_to_warehouse(orders)
    print(f"Loaded {len(orders)} orders")


with DAG(
    dag_id=f"{PROJECT}_12_report_job",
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
    dag_id=f"{PROJECT}_12_incremental_orders",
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
