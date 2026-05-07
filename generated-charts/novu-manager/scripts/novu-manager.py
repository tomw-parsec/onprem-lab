import os
import sys
import json
import requests
import time
import base64
from datetime import datetime

# Import Azure Key Vault libraries
from azure.identity import WorkloadIdentityCredential
from azure.keyvault.secrets import SecretClient

# Import Kubernetes client library
from kubernetes import client, config

# Read configuration from environment variables.
BASE_URL = os.environ.get("NOVU_BASE_URL", "http://host.docker.internal:8081/v1")
EMAIL = os.environ.get("NOVU_EMAIL", "admin@example.com")
PASSWORD = os.environ.get("NOVU_PASSWORD", "StrongPassword123!")
ORG_NAME = os.environ.get("NOVU_ORG_NAME", "Default Org")
ENV_NAME = os.environ.get("NOVU_ENV_NAME", "Production")
VAULT_URL = os.environ.get("AZURE_KEY_VAULT_URL")
VAULT_SECRET_NAME = os.environ.get("AZURE_SECRET_NAME")
# Name of the local Kubernetes Secret to update if no vault info is provided.
LOCAL_SECRET_NAME = os.environ.get("NOVU_API_KEY_SECRET_NAME", "novu-api-key")
# Deployment to restart after secret update.
DEPLOYMENT_TO_RESTART = os.environ.get("NOTIFICATION_SERVICE_NAME", "notification-service")
# Namespace for local secret and deployment (assumed same as release namespace)
NAMESPACE = os.environ.get("NOVU_NAMESPACE", "asset-solutions")  # or use your release namespace


def register_user(session, email, password, first_name="Admin", last_name="User"):
    url = f"{BASE_URL}/auth/register"
    payload = {
        "firstName": first_name,
        "lastName": last_name,
        "email": email,
        "password": password
    }
    response = session.post(url, json=payload)
    if response.status_code == 201:
        print("User registered successfully.")
        return response.json().get("data", {})
    else:
        print(f"Registration failed (status {response.status_code}): {response.text}")
        return None


def login_user(session, email, password):
    url = f"{BASE_URL}/auth/login"
    payload = {"email": email, "password": password}
    response = session.post(url, json=payload)
    if response.status_code in (200, 201):
        print("User logged in successfully.")
        return response.json().get("data", {})
    else:
        raise Exception(f"Login failed (status {response.status_code}): {response.text}")


def get_auth_data(session, email, password, first_name="Admin", last_name="User"):
    data = register_user(session, email, password, first_name, last_name)
    if not data or "token" not in data:
        print("Attempting to log in instead...")
        data = login_user(session, email, password)
    return data


def create_organization(session, token, org_name):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    url = f"{BASE_URL}/organizations"
    payload = {"name": org_name}
    response = session.post(url, json=payload, headers=headers)
    if response.status_code == 201:
        org_data = response.json().get("data", {})
        org_id = org_data.get("_id")
        if org_id:
            print(f"Organization created: {org_id}")
            return org_id
        else:
            raise Exception("Organization ID not found in response.")
    else:
        raise Exception(f"Organization creation failed (status {response.status_code}): {response.text}")


def create_environment(session, token, env_name, organization_id):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    url = f"{BASE_URL}/environments"
    payload = {"name": env_name, "organizationId": organization_id}
    response = session.post(url, json=payload, headers=headers)
    if response.status_code == 201:
        env_data = response.json().get("data", {})
        env_id = env_data.get("_id")
        if env_id:
            print(f"Environment '{env_name}' created: {env_id}")
            return env_id
        else:
            raise Exception("Environment ID not found in response.")
    else:
        raise Exception(f"Environment creation failed (status {response.status_code}): {response.text}")


def get_api_key(session, token):
    headers = {"Authorization": f"Bearer {token}"}
    url = f"{BASE_URL}/environments/api-keys"
    response = session.get(url, headers=headers)
    if response.status_code == 200:
        keys = response.json().get("data", [])
        if keys:
            current_key = keys[0].get("key")
            print(f"Existing API key: {current_key}")
            return current_key
        else:
            print("No existing API keys found.")
            return None
    else:
        raise Exception(f"Failed to list API keys (status {response.status_code}): {response.text}")


def regenerate_api_key(session, token, env_id):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    url = f"{BASE_URL}/environments/api-keys/regenerate"
    payload = {"environmentId": env_id}
    response = session.post(url, json=payload, headers=headers)

    if response.status_code == 201:
        json_response = response.json()
        # Flexible response handling:
        if isinstance(json_response, list):
            first_elem = json_response[0] if json_response else None
            new_key = first_elem.get("key") if isinstance(first_elem, dict) else first_elem
        elif isinstance(json_response, dict):
            if "data" in json_response:
                data = json_response["data"]
                new_key = data.get("key") if isinstance(data, dict) else data
            else:
                new_key = json_response.get("key")
        else:
            new_key = None

        if new_key:
            print(f"New API key generated for environment {env_id}: {new_key}")
            return new_key
        else:
            raise Exception("API key not found in regenerate response.")
    else:
        raise Exception(f"Failed to regenerate API key (status {response.status_code}): {response.text}")


def get_or_create_notification_group(session, token, group_name="Default Notification Group"):
    """
    Retrieves a notification group by name. If it doesn't exist, creates a new one.
    """
    headers = {"Authorization": f"Bearer {token}"}
    url = f"{BASE_URL}/notification-groups"
    response = session.get(url, headers=headers)
    if response.status_code == 200:
        groups = response.json().get("data", [])
        for group in groups:
            if group.get("name") == group_name:
                print(f"Found existing notification group: {group.get('_id')}")
                return group.get("_id")
    # If not found, create a new notification group
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {"name": group_name}
    url = f"{BASE_URL}/notification-groups"
    response = session.post(url, json=payload, headers=headers)
    if response.status_code == 201:
        group_data = response.json().get("data", {})
        group_id = group_data.get("_id")
        print(f"Created new notification group: {group_id}")
        return group_id
    else:
        raise Exception(f"Failed to create notification group (status {response.status_code}): {response.text}")


def get_or_create_in_app_integration(
    session,
    user_token,
    env_id,
    provider_id="novu-in-app",
    channel="in_app",
    integration_name="Novu In-App"
):
    """
    Checks if a Novu In-App integration already exists in the specified environment using the user token.
    If it exists, returns its ID. Otherwise, creates it and returns its ID.

    """
    headers = {
        "Authorization": f"Bearer {user_token}",
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

    integrations_endpoint = f"{BASE_URL}/integrations"

    # List existing integrations
    try:
        response = requests.get(integrations_endpoint, headers=headers)
        if response.ok:
            integrations = response.json().get("data", [])
            for integration in integrations:
                if (
                    integration.get("providerId") == provider_id and
                    integration.get("channel") == channel and
                    integration.get("name") == integration_name and
                    integration.get("environmentId") == env_id
                ):
                    print(f"In-App integration '{integration_name}' already exists in environment {env_id}: {integration.get('_id')}")
                    return integration.get("_id")
        else:
            print(f"Failed to list integrations: HTTP {response.status_code} {response.text}")
    except Exception as e:
        print(f"Error listing integrations: {e}")

    # If not found, create a new integration
    payload = {
        "providerId": provider_id,
        "channel": channel,             # 'in_app'
        "name": integration_name,       # Friendly name for the integration
        "credentials": {},
        "active": True,
        "check": False,
        "environmentId": env_id         # Ensure it goes into the correct environment
    }
    try:
        create_response = requests.post(integrations_endpoint, headers=headers, json=payload)
        if create_response.ok:
            new_integration = create_response.json().get("data", {})
            integration_id = new_integration.get("_id")
            print(f"Created new In-App integration '{integration_name}' in environment {env_id}: {integration_id}")
            return integration_id
        else:
            print(f"Failed to create In-App integration: HTTP {create_response.status_code}")
            print(create_response.text)
            return None
    except Exception as e:
        print(f"Exception during in-app integration creation: {e}")
        return None


def upload_workflows(session, token, workflows_folder="workflows", notification_group_id=None):
    """
    Scan the specified folder for all .json workflow files.
    If a workflow does not contain a valid 'notificationGroupId',
    the provided notification_group_id is injected into the payload.
    """
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    print(f"Scanning workflows folder: {workflows_folder}")

    if not os.path.exists(workflows_folder):
        print(f"Workflows folder '{workflows_folder}' does not exist.")
        return

    files_found = False
    for filename in os.listdir(workflows_folder):
        if filename.endswith(".json"):
            files_found = True
            print(f"Found workflow file: {filename}")
            filepath = os.path.join(workflows_folder, filename)
            try:
                with open(filepath, "r") as file:
                    workflow_data = json.load(file)
            except Exception as e:
                print(f"Error reading {filename}: {e}")
                continue

            # If notificationGroupId is missing or invalid, inject the default one.
            if ("notificationGroupId" not in workflow_data or
                    not isinstance(workflow_data["notificationGroupId"], str) or
                    not workflow_data["notificationGroupId"].strip()):
                if notification_group_id:
                    workflow_data["notificationGroupId"] = notification_group_id
                    print(f"Added notificationGroupId {notification_group_id} to workflow '{filename}'.")
                else:
                    print(f"Workflow '{filename}' is missing a valid 'notificationGroupId' and no default is provided. Skipping.")
                    continue

            print(f"Uploading workflow '{filename}'...")
            url = f"{BASE_URL}/workflows"
            response = session.post(url, json=workflow_data, headers=headers)
            if response.status_code in (200, 201):
                print(f"Workflow '{filename}' uploaded successfully.")
            else:
                print(f"Failed to upload workflow '{filename}': {response.status_code} {response.text}")

    if not files_found:
        print(f"No workflow JSON files found in folder '{workflows_folder}'.")


def update_vault_secret(vault_url, secret_name, secret_value):
    """
    Updates the specified Azure Key Vault secret with the provided secret_value.
    Uses WorkloadIdentityCredential for authentication.
    """
    try:
        # Check if secret_value is already a list
        if isinstance(secret_value, list):
            if secret_value and isinstance(secret_value[0], dict) and "key" in secret_value[0]:
                secret_value = secret_value[0]["key"]
                print(f"Extracted key from list: {secret_value}")
        else:
            # Attempt to parse secret_value as JSON if it's a string
            try:
                parsed = json.loads(secret_value)
                if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict) and "key" in parsed[0]:
                    secret_value = parsed[0]["key"]
                    print(f"Extracted key from JSON string: {secret_value}")
            except Exception as parse_error:
                print(f"Could not parse secret_value as JSON: {parse_error}. Using original value.")

        credential = WorkloadIdentityCredential()
        client = SecretClient(vault_url=vault_url, credential=credential)
        updated_secret = client.set_secret(secret_name, secret_value)
        print(f"Updated Azure Vault secret '{secret_name}' with new API key.")
        return updated_secret
    except Exception as e:
        raise Exception(f"Failed to update Azure Vault secret: {e}")


def get_vault_secret(vault_url, secret_name):
    """
    Retrieves a secret value from the specified Key Vault using WorkloadIdentityCredential.
    """
    try:
        credential = WorkloadIdentityCredential()
        client = SecretClient(vault_url=vault_url, credential=credential)
        secret_bundle = client.get_secret(secret_name)
        token = secret_bundle.value
        print(f"Retrieved token from vault secret '{secret_name}'.")
        return token
    except Exception as e:
        raise Exception(f"Failed to retrieve vault secret '{secret_name}': {e}")


def list_workflows():
    """
    Retrieves the Novu API token from Azure Key Vault and then uses it to call
    the Novu API endpoint for listing workflows.
    Expects the following environment variables:
      - AZURE_KEY_VAULT_URL: The URL of your Key Vault.
      - AZURE_SECRET_NAME: The name of the secret containing the Novu API token.
      - NOVU_BASE_URL: The base URL for the Novu API.
    """
    vault_url = os.environ.get("AZURE_KEY_VAULT_URL")
    vault_secret_name = os.environ.get("AZURE_SECRET_NAME")
    novu_base_url = os.environ.get("NOVU_BASE_URL", "http://novu-api.digital-twins:3000/v1")

    if not vault_url or not vault_secret_name:
        print("Error: AZURE_KEY_VAULT_URL or AZURE_SECRET_NAME is not set.")
        return

    try:
        token = get_vault_secret(vault_url, vault_secret_name)
    except Exception as e:
        print(e)
        return

    if not token:
        print("Failed to retrieve token from Key Vault.")
        return

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json"
    }
    endpoint = f"{novu_base_url}/workflows"
    try:
        response = requests.get(endpoint, headers=headers)
        if response.ok:
            print("Workflows retrieved successfully:")
            print(response.json())
        else:
            print(f"Failed to list workflows: HTTP {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"Exception when calling the API: {e}")


def update_local_secret(secret_name, new_api_key, namespace):
    try:
        config.load_incluster_config()
    except Exception as e:
        print("Failed to load in-cluster config:", e)
        return

    v1 = client.CoreV1Api()

    # If new_api_key is a list, try to extract the "key" from the first element.
    if isinstance(new_api_key, list):
        if new_api_key and isinstance(new_api_key[0], dict) and "key" in new_api_key[0]:
            print("Extracting key from list of keys...")
            new_api_key = new_api_key[0]["key"]
        else:
            # As fallback, convert the list to a string.
            new_api_key = str(new_api_key)

    try:
        encoded_key = base64.b64encode(new_api_key.encode("utf-8")).decode("utf-8")
    except Exception as encode_error:
        print(f"Error encoding API key: {encode_error}")
        return

    try:
        # Try to read the secret.
        secret = v1.read_namespaced_secret(secret_name, namespace)
        if not secret.data:
            secret.data = {}
        secret.data["novu-api-key"] = encoded_key
        patch = {"data": secret.data}
        v1.patch_namespaced_secret(secret_name, namespace, patch)
        print(f"Successfully updated local Kubernetes secret '{secret_name}' with new API key.")
    except client.exceptions.ApiException as e:
        # If the secret is not found (404), create it.
        if e.status == 404:
            print(f"Secret '{secret_name}' not found in namespace '{namespace}'. Creating a new secret.")
            metadata = client.V1ObjectMeta(name=secret_name, namespace=namespace)
            new_secret = client.V1Secret(
                api_version="v1",
                kind="Secret",
                metadata=metadata,
                data={"novu-api-key": encoded_key}
            )
            try:
                v1.create_namespaced_secret(namespace=namespace, body=new_secret)
                print(f"Successfully created local Kubernetes secret '{secret_name}' with new API key.")
            except client.exceptions.ApiException as create_err:
                print(f"Failed to create secret '{secret_name}': {create_err}")
        else:
            print(f"Failed to read secret '{secret_name}' in namespace '{namespace}': {e}")


def restart_deployment(deployment_name, namespace):
    try:
        config.load_incluster_config()
    except Exception as e:
        print("Failed to load in-cluster config:", e)
        return
    apps_v1 = client.AppsV1Api()
    now = datetime.utcnow().isoformat() + "Z"
    patch = {
      "spec": {
         "template": {
            "metadata": {
               "annotations": {
                  "kubectl.kubernetes.io/restartedAt": now
               }
            }
         }
      }
    }
    try:
        apps_v1.patch_namespaced_deployment(deployment_name, namespace, patch)
        print(f"Deployment '{deployment_name}' in namespace '{namespace}' has been restarted.")
    except client.exceptions.ApiException as e:
        print(f"Failed to restart deployment '{deployment_name}': {e}")


def block_indefinitely():
    print("Entering infinite loop. Container will not exit. Exec into the container for debugging.")
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        print("Exiting infinite loop.")


def main():
    session = requests.Session()

    # Authenticate (register or login)
    auth_data = get_auth_data(session, EMAIL, PASSWORD)
    token = auth_data.get("token")
    if not token:
        raise Exception("Failed to retrieve JWT token from authentication response.")

    # Create organization and then environment (passing org_id)
    org_id = create_organization(session, token, ORG_NAME)
    env_id = create_environment(session, token, ENV_NAME, org_id)

    # Retrieve or regenerate API key
    # current_key = get_api_key(session, token)
    # if not current_key:
    #    print("No API key found; proceeding to regenerate one.")
    new_api_key = regenerate_api_key(session, token, env_id)

    # Get or create the default notification group.
    notification_group_id = get_or_create_notification_group(
        session,
        token,
        group_name="Asset Manager Notification Group"
    )

    # Create or reuse an in-app channel named "Novu In-App"
    integration_id = get_or_create_in_app_integration(
        session,
        token,
        env_id=env_id,
        provider_id="novu",
        channel="in_app",
        integration_name="Novu In-App"
    )

    # Upload workflows from the 'workflows' folder, injecting the notification group ID where needed.
    upload_workflows(session, token, workflows_folder="./", notification_group_id=notification_group_id)

    # Update Azure Key Vault secret with the new API key if provided
    if VAULT_URL and VAULT_SECRET_NAME:
        update_vault_secret(VAULT_URL, VAULT_SECRET_NAME, new_api_key)
    else:
        print("Azure Key Vault details not provided; updating local Kubernetes secret instead.")
        update_local_secret(LOCAL_SECRET_NAME, new_api_key, NAMESPACE)
        restart_deployment(DEPLOYMENT_TO_RESTART, NAMESPACE)

    # Call the Novu API endpoint for listing workflows
    # list_workflows()

    # block_indefinitely()


if __name__ == "__main__":
    try:
        # Load in-cluster config for Kubernetes client usage.
        try:
            config.load_incluster_config()
        except Exception as e:
            print("Could not load in-cluster config:", e)
        main()
    except Exception as e:
        print(f"Automation failed: {e}")
        sys.exit(1)