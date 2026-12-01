"""
Exercise 12 solution: How Airflow remembers

Part A -- task_state_store
    The task stores the job id right after submitting. A retry is the same
    task instance in the same run, so it sees that id and reattaches
    instead of submitting a second job: one line per run in
    12_jobs_submitted.log, however often the task is retried.

Part B -- asset_state_store
    The task keeps a watermark (the time of the newest order it loaded) on
    the ORDERS asset. Each run loads only orders after the watermark, then
    moves it forward. The state lives on the asset, so it survives across
    runs; any other task that declares ORDERS as an inlet or outlet can
    read it too (e.g. a reporting DAG asking "loaded up to when?").

    Note that the watermark is only moved after the rows are written. If
    the write fails, the next run loads the same orders again instead of
    skipping them.

The questions
    1. XCom is scoped to one DAG run, and a task's XComs are wiped each
       time it starts a new try. In part A, even if you ti.xcom_push() the
       job id before the failure, the retry finds nothing: Airflow cleared
       it when the retry started. In part B the next run starts with no
       XComs at all.
    2. task_state_store is scoped to one task instance, (dag_id, run_id,
       task_id, map_index): a new run is a new task instance, with an
       empty store. It remembers across retries, not across runs.

    Before Airflow 3.3 people kept watermarks in Airflow Variables. That
    works, but a Variable is global: nothing ties it to the data it
    describes, and any DAG can overwrite it. Asset state is attached to
    the asset and shows up next to it.

Two more things worth knowing:
    * Clearing a task in the UI wipes its task_state_store by default
      (since 3.4), so a cleared task submits a fresh job. That is usually
      what you want after fixing a bug.
    * State values must be JSON-serializable and small (64 KB by default):
      store a job id or a timestamp, not the data itself.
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
def run_report_job(ti, run_id, task_state_store):
    job_id = task_state_store.get("job_id")
    if job_id:
        print(f"Try {ti.try_number}: reattaching to {job_id}")
    else:
        job_id = submit_job(run_id)
        task_state_store.set("job_id", job_id)  # remember it *before* anything can fail
    if ti.try_number == 1:
        raise ConnectionError(f"Lost the connection to {job_id} -- it is still running")
    wait_for_job(job_id)


# --- Part B ---------------------------------------------------------------
def load_orders(asset_state_store):
    state = asset_state_store[ORDERS]
    until = pendulum.now("UTC")
    watermark = state.get("watermark")  # None on the very first run
    since = pendulum.parse(watermark) if watermark else until.start_of("day")

    orders = fetch_orders(since=since, until=until)
    with open(f"{DATA}/12_orders_loaded.csv", "a") as out:
        for o in orders:
            out.write(f"{o['order_id']},{o['placed_at'].to_iso8601_string()},{o['amount']}\n")

    if orders:
        state.set("watermark", orders[-1]["placed_at"].to_iso8601_string())
    print(f"Loaded {len(orders)} new orders after {since.to_iso8601_string()}")


with DAG(
    dag_id="solution_12_report_job",
    description="Submits an expensive report job",
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    tags=["solution", "state"],
):
    PythonOperator(
        task_id="run_report_job",
        python_callable=run_report_job,
        retries=2,
        retry_delay=timedelta(seconds=10),
    )

with DAG(
    dag_id="solution_12_incremental_orders",
    description="Loads new orders from the shop",
    schedule=None,
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Brussels"),
    tags=["solution", "state"],
):
    PythonOperator(
        task_id="load_orders",
        python_callable=load_orders,
        outlets=[ORDERS],
    )
