@echo off
cd /d "%~dp0"
echo Resume the Dedicated SQL pool (takes 1-3 minutes)...
docker compose exec airflow bash /opt/airflow/project/airflow/sql_pool.sh resume > test_output\sql_pool_resume.txt 2>&1
type test_output\sql_pool_resume.txt
echo DONE >> test_output\sql_pool_resume.txt
pause
