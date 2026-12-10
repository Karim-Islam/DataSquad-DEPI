@echo off
cd /d "%~dp0"
echo Sign in to Azure: open the link below in your browser and enter the code shown.
echo.
docker compose exec airflow az login --use-device-code
docker compose exec airflow az account show --query "{subscription:name, user:user.name}" -o table > test_output\2_login.txt 2>&1
type test_output\2_login.txt
echo DONE >> test_output\2_login.txt
pause
