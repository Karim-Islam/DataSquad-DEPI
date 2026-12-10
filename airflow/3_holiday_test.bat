@echo off
cd /d "%~dp0"
echo Holiday test: 25 Dec 2025 should be skipped (does not touch Azure)...
docker compose exec airflow airflow dags test p11_stock_indicators -c "{\"run_date\": \"2025-12-25\"}" > test_output\3_holiday.txt 2>&1
findstr /i /c:"holiday" /c:"skipp" /c:"state=" test_output\3_holiday.txt
echo DONE >> test_output\3_holiday.txt
pause
