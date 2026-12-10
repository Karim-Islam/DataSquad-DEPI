@echo off
cd /d "%~dp0"
echo Switching on the DAG. Airflow then starts the run for the last trading day by itself.
echo The Dedicated SQL pool must be running.
docker compose exec airflow airflow dags unpause p11_stock_indicators > test_output\4_switch_on.txt 2>&1
type test_output\4_switch_on.txt
echo DONE >> test_output\4_switch_on.txt
pause
