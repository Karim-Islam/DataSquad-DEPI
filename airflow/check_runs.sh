#!/usr/bin/env bash
# Prints the latest runs of the DAG and the task states of the newest one (used by 5_check_runs.bat).
airflow dags list-runs -d p11_stock_indicators
RUN_ID=$(airflow dags list-runs -d p11_stock_indicators -o plain 2>/dev/null | awk 'NR==2{print $2}')
echo
echo "Task states for run: $RUN_ID"
airflow tasks states-for-dag-run p11_stock_indicators "$RUN_ID"
