# Airflow 2.10 + our extract libraries + dbt in its own virtual environment.
FROM apache/airflow:2.10.5-python3.11

USER root
# ODBC Driver 18 for SQL Server - needed by dbt-synapse to reach the Dedicated SQL pool
# Azure CLI - the container signs in once with `az login --use-device-code` (no secrets in .env)
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl gnupg2 unixodbc \
 && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
 && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list -o /etc/apt/sources.list.d/mssql-release.list \
 && apt-get update \
 && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
 && curl -sL https://aka.ms/InstallAzureCLIDeb | bash \
 && apt-get clean && rm -rf /var/lib/apt/lists/*

USER airflow
# Folder for the Azure CLI sign-in; kept in a Docker volume so it survives rebuilds
RUN mkdir -p /home/airflow/.azure
# Pin Airflow itself so these installs can never upgrade or downgrade it
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" \
        yfinance pandas azure-identity azure-storage-file-datalake python-dotenv requests

# dbt lives in a separate venv: its dependencies would otherwise clash with Airflow's.
# Pinned to the same versions as the laptop: dbt 2.x is not supported by dbt-synapse.
RUN python -m venv /opt/airflow/dbt_venv \
 && /opt/airflow/dbt_venv/bin/pip install --no-cache-dir "dbt-core~=1.8.0" "dbt-fabric~=1.8.0" "dbt-synapse==1.8.5"
