"""Helper (not a DAG): start a Synapse pipeline and wait for it, through the Synapse REST API.

Signs in with the service principal in the AZURE_TENANT_ID / AZURE_CLIENT_ID /
AZURE_CLIENT_SECRET environment variables (from .env), so no secret is written in code.
The principal needs the "Synapse Administrator" role in Synapse Studio > Manage > Access control.
"""
import logging
import os
import time

import requests
from azure.identity import DefaultAzureCredential

API = "2020-12-01"

# Blank AZURE_* values (from an empty .env line) would make DefaultAzureCredential try a
# service principal and fail. Drop them so the container's `az login` session is used.
for _var in ("AZURE_TENANT_ID", "AZURE_CLIENT_ID", "AZURE_CLIENT_SECRET"):
    if not os.environ.get(_var):
        os.environ.pop(_var, None)
log = logging.getLogger(__name__)


def run_synapse_pipeline(pipeline_name: str, parameters: dict | None = None,
                         poll_seconds: int = 30, timeout_minutes: int = 60) -> str:
    workspace = os.environ["SYN_WORKSPACE"]
    base = f"https://{workspace}.dev.azuresynapse.net"
    token = DefaultAzureCredential().get_token("https://dev.azuresynapse.net/.default").token
    headers = {"Authorization": f"Bearer {token}"}

    r = requests.post(f"{base}/pipelines/{pipeline_name}/createRun?api-version={API}",
                      headers=headers, json=parameters or {}, timeout=60)
    r.raise_for_status()
    run_id = r.json()["runId"]
    log.info("Started pipeline %s run_id=%s", pipeline_name, run_id)

    deadline = time.time() + timeout_minutes * 60
    while time.time() < deadline:
        time.sleep(poll_seconds)
        s = requests.get(f"{base}/pipelineruns/{run_id}?api-version={API}",
                         headers=headers, timeout=60)
        s.raise_for_status()
        status = s.json().get("status")
        log.info("pipeline %s status=%s", pipeline_name, status)
        if status == "Succeeded":
            return run_id
        if status in ("Failed", "Cancelled"):
            raise RuntimeError(f"Synapse pipeline {pipeline_name} {status}: {s.json().get('message')}")
    raise TimeoutError(f"Synapse pipeline {pipeline_name} still running after {timeout_minutes} min")
