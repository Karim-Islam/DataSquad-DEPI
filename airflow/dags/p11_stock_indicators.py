"""Project 11 - Stock Market Indicators: daily pipeline.

is_trading_day -> extract_prices -> spark_and_load (Synapse pipeline pl_daily) -> dbt_build

Schedule: 23:00 UTC Monday-Friday (after the New York close).
Run date = the end of the schedule interval, i.e. the trading day that just closed.
Manual run for any date (Trigger DAG w/ config):  {"run_date": "2026-12-07"}
Holiday test from a terminal:
    docker compose exec airflow airflow dags test p11_stock_indicators -c '{"run_date": "2025-12-25"}'
"""
import csv
import logging
import os
from datetime import date, datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator, ShortCircuitOperator

from p11_synapse import run_synapse_pipeline

PROJECT = Path(os.getenv("P11_PROJECT_DIR", "/opt/airflow/project"))
DBT_DIR = PROJECT / "dbt" / "stock_indicators"
DBT_BIN = "/opt/airflow/dbt_venv/bin/dbt"


def p11_run_date(dag_run, data_interval_end) -> str:
    conf = (dag_run.conf or {}) if dag_run else {}
    return conf.get("run_date") or data_interval_end.strftime("%Y-%m-%d")


def is_trading_day(**context) -> bool:
    run_date = date.fromisoformat(p11_run_date(context["dag_run"], context["data_interval_end"]))
    with open(PROJECT / "config" / "us_market_holidays.csv", newline="", encoding="utf-8") as f:
        holidays = {row["holiday_date"]: row["holiday_name"] for row in csv.DictReader(f)}
    if run_date.weekday() >= 5:
        logging.info("%s is a weekend day - skipping the run", run_date)
        return False
    if run_date.isoformat() in holidays:
        logging.info("%s is a US market holiday (%s) - skipping the run",
                     run_date, holidays[run_date.isoformat()])
        return False
    logging.info("%s is a trading day - continuing", run_date)
    return True


def spark_and_load(**_):
    run_synapse_pipeline(os.getenv("SYN_PIPELINE", "pl_daily"))


default_args = {
    "owner": "depi-team",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="p11_stock_indicators",
    description="Daily stock indicators: extract -> Spark -> COPY INTO -> dbt",
    schedule="0 23 * * 1-5",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    user_defined_macros={"p11_run_date": p11_run_date},
    tags=["depi", "project-11"],
) as dag:

    check_day = ShortCircuitOperator(
        task_id="is_trading_day",
        python_callable=is_trading_day,
    )

    extract = BashOperator(
        task_id="extract_prices",
        bash_command=(
            f"cd {PROJECT} && python extract/extract_prices.py "
            "--run-date {{ p11_run_date(dag_run, data_interval_end) }} --days-back 7"
        ),
    )

    spark_load = PythonOperator(
        task_id="spark_and_load",
        python_callable=spark_and_load,
        execution_timeout=timedelta(minutes=60),
    )

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"cd {DBT_DIR} && {DBT_BIN} build --profiles-dir . --target dev",
    )

    check_day >> extract >> spark_load >> dbt_build
