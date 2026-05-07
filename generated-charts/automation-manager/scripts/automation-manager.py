import os
import json
import subprocess
import re
import requests

SCRIPT_DIR = "./"


# Keycloak orgId resolver
def get_keycloak_client_id(
    keycloak_url: str,
    realm: str,
    client_id: str,
    client_secret: str,
    target_client_id: str
) -> str:
    token_url = f"{keycloak_url}/realms/{realm}/protocol/openid-connect/token"
    clients_url = f"{keycloak_url}/admin/realms/{realm}/clients"

    token_response = requests.post(
        token_url,
        data={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        },
    )
    token_response.raise_for_status()
    access_token = token_response.json()["access_token"]

    headers = {"Authorization": f"Bearer {access_token}"}
    clients_response = requests.get(clients_url, headers=headers)
    clients_response.raise_for_status()
    clients = clients_response.json()

    for client in clients:
        if client.get("clientId") == target_client_id:
            return client.get("id")

    raise ValueError(f"Client ID '{target_client_id}' not found in realm '{realm}'.")


# -- Environment Variables --
DOMAIN = os.environ.get("domain")
TOKEN = os.environ.get("token")
CONTAINER_REGISTRY = os.environ.get("containerRegistry")
ASSET_MANAGER_HOST = os.environ.get("assetManagerHost", "")

KEYCLOAK_URL = os.environ.get("keycloakUrl")
KEYCLOAK_REALM = os.environ.get("keycloakRealm", "unity")
KEYCLOAK_CLIENT_ID = os.environ.get("keycloakClientId", "mini-usf")
KEYCLOAK_CLIENT_SECRET = os.environ.get("keycloakClientSecret")
TARGET_CLIENT_ID = os.environ.get("orgClientId")

ORG_ID = os.environ.get("orgId")

APPS_LIST = os.environ.get("APPS_LIST", "")

if not ORG_ID:
    ORG_ID = get_keycloak_client_id(
        KEYCLOAK_URL,
        KEYCLOAK_REALM,
        KEYCLOAK_CLIENT_ID,
        KEYCLOAK_CLIENT_SECRET,
        TARGET_CLIENT_ID
    )
    print(f"🔁 orgId retrieved dynamically: {ORG_ID}")
else:
    print(f"✅ orgId loaded from environment: {ORG_ID}")


def oras_login():
    registry = os.environ["containerRegistry"]
    username = os.environ["ACR_USERNAME"]
    password = os.environ["ACR_PASSWORD"]

    # Extract hostname only — oras login rejects paths like "host/namespace"
    registry_host = registry.split("/")[0]

    subprocess.run(
        ["oras", "login", registry_host, "--username", username, "--password-stdin"],
        input=password.encode(),
        check=True,
    )
    print(f"🔐 Logged in to {registry_host} using ORAS")


def pull_and_load_apps(apps_dir, apps_str, registry):
    apps = [app.strip() for app in apps_str.split(',')]
    local_dir = apps_dir
    os.makedirs(local_dir, exist_ok=True)
    results = []

    for app in apps:
        name, version = app.split(':')
        artifact = f"{registry}/automation/apps/{name}:{version}"
        print(f"📦 Pulling {artifact}")
        subprocess.run([
            "oras", "pull", artifact,
            "--output", local_dir
        ], check=True)

        file_path = os.path.join(local_dir, f"{name}.json")
        with open(file_path) as f:
            config = json.load(f)
            results.append((name, version, config))

    return results


def resolve_globals(text: str) -> str:
    return (
        text.replace("{{domain}}", DOMAIN)
            .replace("{{orgId}}", ORG_ID)
            .replace("{{token}}", TOKEN)
            .replace("{{containerRegistry}}", CONTAINER_REGISTRY)
            .replace("{{assetManagerHost}}", ASSET_MANAGER_HOST)
    )


def replace_placeholders(text: str, context: dict) -> str:
    result = resolve_globals(text)
    for key, val in context.items():
        result = result.replace(f"{{{{{key}}}}}", val)
    return result


def parse_http_blocks(content: str):
    if not content:
        return []

    blocks = re.split(r'(?m)^###([^\n]*)', content)
    requests_list = []

    for i in range(1, len(blocks), 2):
        title = blocks[i].strip() or "Untitled"
        body_block = blocks[i + 1].strip()
        lines = body_block.splitlines()
        method_line = next((l for l in lines if l.startswith(('POST', 'PUT', 'GET', 'DELETE'))), None)
        if not method_line:
            print(f"⚠️ Skipping '{title}': no HTTP method line found.")
            continue

        method, url = method_line.split(" ", 1)
        headers = {}
        body_lines = []
        collecting_body = False

        for line in lines:
            if collecting_body:
                body_lines.append(line)
            elif line.strip() == "":
                collecting_body = True
            elif ':' in line:
                key, val = line.split(':', 1)
                headers[key.strip()] = val.strip()

        try:
            body_raw = "\n".join(body_lines)
            body = json.loads(resolve_globals(body_raw)) if body_lines else None
        except json.JSONDecodeError as e:
            print(f"❌ JSON parsing failed in '{title}': {e}")
            continue

        requests_list.append({
            "title": title,
            "method": method,
            "url": url.strip(),
            "headers": headers,
            "body": body
        })

    return requests_list


def change_app_state(org_id: str, app_id: str, app_version: str, target_status: str, token: str, domain: str):
    url = f"{domain}automation/v1alpha/organizations/{org_id}/apps/{app_id}/versions/{app_version}/status/{target_status}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    print(f"🔄 Changing app state to '{target_status}': {app_id} v{app_version}")
    try:
        response = requests.post(url, headers=headers)
        if 200 <= response.status_code < 300:
            print(f"✅ App status changed to '{target_status}'")
        else:
            print(f"❌ Failed to change app status: {response.status_code} {response.text}")
    except Exception as e:
        print(f"❌ Exception during app status change: {e}")


def certify_app_version(app_id: str, app_version: str, token: str, domain: str):
    url = f"{domain}automation/v1alpha/admin/apps/{app_id}/versions/{app_version}/certify"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    payload = {
        "certified": True
    }

    print(f"🛡️ Certifying app: {app_id} v{app_version}")
    try:
        response = requests.patch(url, headers=headers, json=payload)
        if 200 <= response.status_code < 300:
            print(f"✅ App certified: {app_id} v{app_version}")
        else:
            print(f"❌ Certification failed: {response.status_code} {response.text}")
    except Exception as e:
        print(f"❌ Exception during certification: {e}")


def publish_app_version(org_id: str, app_id: str, app_version: str, token: str, domain: str):
    url = f"{domain}automation/v1alpha/organizations/{org_id}/apps/{app_id}/versions/{app_version}/publish"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    print(f"📢 Publishing app version: {app_id} {app_version}")
    try:
        response = requests.post(url, headers=headers)
        if 200 <= response.status_code < 300:
            print(f"✅ Published version {app_version} of app {app_id}")
        else:
            print(f"❌ Failed to publish version {app_version} of app {app_id}: {response.status_code} {response.text}")
    except Exception as e:
        print(f"❌ Exception during publish: {e}")


def send_request(method, url, headers, body, title, context):
    url = replace_placeholders(url, context)
    headers = {k: replace_placeholders(v, context) for k, v in headers.items()}
    print(f"🌐 Sending request: {method} {url}")

    try:
        response = requests.request(method, url, headers=headers, json=body)
        if 200 <= response.status_code < 300:
            print(f"✅ {title}: {response.status_code}")
            try:
                data = response.json()
                if title.lower().startswith("add "):
                    context["AppId"] = data.get("app", {}).get("id", "")
                    context["AppVersion"] = data.get("version", "")
                    print(f"🧩 Stored appId={context.get('AppId')}, version={context.get('AppVersion')}")
            except Exception:
                pass
        else:
            print(f"❌ {title}: {response.status_code} {response.text}")
    except Exception as e:
        print(f"❌ {title}: Request failed — {e}")


def create_apps_from_json(json_dir, org_id, token, domain):
    """
    Create apps from JSON files in the given directory using the admin PUT endpoint.
    """
    ADMIN_PUT_URL = f"{domain}automation/v1alpha/admin/organizations/{org_id}/apps"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    for filename in os.listdir(json_dir):
        if filename.endswith(".json"):
            path = os.path.join(json_dir, filename)
            print(f"📄 Processing JSON file: {filename}")
            with open(path, "r") as f:
                raw = f.read()
                resolved = resolve_globals(raw)
                payload = json.loads(resolved)
            try:
                resp = requests.put(ADMIN_PUT_URL, headers=headers, json=payload)
                if 200 <= resp.status_code < 300:
                    print(f"✅ Successfully PUT {filename}: {resp.status_code}")
                elif resp.status_code == 409:
                    try:
                        payload = resp.json()
                        if payload.get("code") == 58 and "Available State" in payload.get("detail", ""):
                            print(f"🟢 {filename} already exists and is in Available state. Skipping.")
                        else:
                            print(f"❌ Failed PUT {filename}: 409 {json.dumps(payload)}")
                    except Exception:
                        print(f"❌ Failed PUT {filename}: 409 {resp.text}")
                else:
                    print(f"❌ Failed PUT {filename}: {resp.status_code} {resp.text}")
            except Exception as e:
                print(f"❌ Exception PUT {filename}: {e}")


def main():
    mode = os.environ.get("mode", "http").lower()
    print(f"🚦 Running in mode: {mode}")

    if mode == "json":
        apps_dir = os.environ.get("jsonDir", "/tmp/apps")
        oras_login()
        pull_and_load_apps(apps_dir, APPS_LIST, CONTAINER_REGISTRY)
        create_apps_from_json(apps_dir, ORG_ID, TOKEN, DOMAIN)
    else:
        for filename in os.listdir(SCRIPT_DIR):
            if filename.endswith(".http"):
                path = os.path.join(SCRIPT_DIR, filename)
                print(f"📄 Processing file: {filename}")
                with open(path, "r") as f:
                    content = f.read()
                    context = {}
                    for req in parse_http_blocks(content):
                        send_request(
                            req["method"],
                            req["url"],
                            req["headers"],
                            req["body"],
                            req["title"],
                            context
                        )

                    if context.get("AppId") and context.get("AppVersion"):
                        # Change app state to Available
                        change_app_state(ORG_ID, context["AppId"], context["AppVersion"], "Available", TOKEN, DOMAIN)
                        # Certify App Version
                        certify_app_version(context["AppId"], context["AppVersion"], TOKEN, DOMAIN)
                        # Publish the app version
                        publish_app_version(ORG_ID, context["AppId"], context["AppVersion"], TOKEN, DOMAIN)
                        print(f"📢 App published: {context['AppId']} v{context['AppVersion']}")


if __name__ == "__main__":
    main()
