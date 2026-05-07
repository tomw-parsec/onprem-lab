# Novu Manager Helm Chart

This Helm chart deploys the **Novu Manager** solution as a Kubernetes Job. The solution automates interactions with the Novu API—such as user registration (or login), organization and environment creation, workflow uploads, and updating an Azure Key Vault secret with a newly generated API key. It leverages Azure Workload Identity so that the pod can authenticate using a Managed Identity (MA) federated with a Kubernetes Service Account (SA).

## Overview

The chart includes the following components:

- **Python Script & Workflows:**  
  The `novu-manager.py` script and associated workflow JSON files are packaged into a ConfigMap. These files are mounted into the container at `/app`.

- **Kubernetes Job:**  
  A Job runs the Python script using a lightweight Python image. The job installs the required Python packages (`requests`, `azure-identity`, and `azure-keyvault-secrets`) before executing the script.

- **Managed Identity & Workload Identity Integration:**  
  The solution uses Azure Workload Identity to enable your pod to obtain Azure credentials via a user-assigned Managed Identity. A dedicated service account is created (e.g. `novu-manager-sa`) with annotations that specify the Managed Identity’s client ID. A projected volume is defined to mount the federated token file into the pod.

- **Federated Credential Hook:**  
  A pre-install (or pre-upgrade) hook job creates a federated credential on the Managed Identity. This federates the Managed Identity with the Kubernetes Service Account by linking the identity to the subject format  
  `system:serviceaccount:<namespace>:<serviceAccountName>`.

## Prerequisites

- An AKS (or Kubernetes) cluster with [Azure Workload Identity](https://learn.microsoft.com/azure/active-directory/workload-identity) configured.
- The Azure Workload Identity webhook is installed and running in the cluster.
- A user-assigned Managed Identity exists in your Azure subscription.
- The Managed Identity must have the **Key Vault Secrets User** role on the appropriate Key Vault.
- [Helm 3](https://helm.sh/) is installed and configured.
- (Optional) Azure CLI is installed if you plan to use the federated credential hook.

## Installation

1. **Configure Values:**

   Edit `values.yaml` (or override via `--set`) with the necessary parameters. For example, update:

   ```yaml
   env:
     NOVU_BASE_URL: "http://novu-api.digital-twins:3000/v1"
     NOVU_EMAIL: "admin@default.org"
     NOVU_PASSWORD: "<StrongPassword>>"
     NOVU_ORG_NAME: "Default Org"
     NOVU_ENV_NAME: "Production"
     AZURE_KEY_VAULT_URL: "https://<your-key-vault>.vault.azure.net/"
     AZURE_SECRET_NAME: "novu-api-key"
   
   serviceAccount:
     name: novu-manager-sa
     managedIdentityClientId: "<SA Id>"

2. **Deploy the Chart:**

    Use Helm to install or upgrade the release:
    ```Bash
   helm upgrade --install novu-manager helm-charts/novu-manager \
    --namespace digital-twins \
    --create-namespace \
    --set serviceAccount.managedIdentityClientId=<your-managed-identity-client-id> 
    ```
