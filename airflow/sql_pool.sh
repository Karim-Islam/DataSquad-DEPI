#!/usr/bin/env bash
# Resume / pause / show the Dedicated SQL pool with the container's az login. Usage: sql_pool.sh resume|pause|show
set -e
RG=$(az synapse workspace list --query "[?name=='$SYN_WORKSPACE'].resourceGroup | [0]" -o tsv)
echo "workspace=$SYN_WORKSPACE pool=$SYN_DEDICATED_POOL resource_group=$RG"
if [ "$1" != "show" ]; then az synapse sql pool "$1" --name "$SYN_DEDICATED_POOL" --workspace-name "$SYN_WORKSPACE" --resource-group "$RG" -o none; fi
az synapse sql pool show --name "$SYN_DEDICATED_POOL" --workspace-name "$SYN_WORKSPACE" --resource-group "$RG" --query "{pool:name, status:status}" -o table
