@echo off
cd /d "%~dp0"
docker compose exec airflow airflow dags pause p11_stock_indicators
docker compose stop
pause
