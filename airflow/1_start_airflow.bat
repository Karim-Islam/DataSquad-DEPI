@echo off
cd /d "%~dp0"
echo Building and starting Airflow (first build takes 5-10 minutes)...
docker compose up -d --build > test_output\1_start.txt 2>&1
type test_output\1_start.txt
echo.
echo Waiting 60 seconds for Airflow to start...
timeout /t 60 /nobreak > nul
docker compose ps >> test_output\1_start.txt 2>&1
docker compose ps
echo DONE >> test_output\1_start.txt
pause
