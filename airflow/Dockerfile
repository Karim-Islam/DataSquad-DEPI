# Airflow 2.10 + our extract libraries + dbt in its own virtual environment.
FROM apache/airflow:2.10.5-python3.11

USER root
# ODBC Driver 18 for SQL Server - needed by dbt-synapse to reach the Dedicated SQL pool
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl gnupg2 unixodbc \
 && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
 && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list -o /etc/apt/sources.list.d/mssql-release.list \
 && apt-get update \
 && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
 && apt-get clean && rm -rf /var/lib/apt/lists/*

USER airflow
# Pin Airflow itself so these installs can never upgrade or downgrade it
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" \
        yfinance pandas azure-identity azure-storage-file-datalake python-dotenv requests

# dbt lives in a separate venv: its dependencies would otherwise clash with Airflow's
RUN python -m venv /opt/airflow/dbt_venv \
 && /opt/airflow/dbt_venv/bin/pip install --no-cache-dir dbt-synapse
