@echo off
cd /d "%~dp0"
docker compose exec airflow bash /opt/airflow/project/airflow/check_runs.sh > test_output\5_runs.txt 2>&1
type test_output\5_runs.txt
echo DONE >> test_output\5_runs.txt
pause
