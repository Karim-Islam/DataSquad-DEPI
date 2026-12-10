@echo off
cd /d "%~dp0"
echo Pause the Dedicated SQL pool (takes 1-3 minutes)...
docker compose exec airflow bash /opt/airflow/project/airflow/sql_pool.sh pause > test_output\sql_pool_pause.txt 2>&1
type test_output\sql_pool_pause.txt
echo DONE >> test_output\sql_pool_pause.txt
pause
