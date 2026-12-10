#!/usr/bin/env python3
"""Lab 2 setup: give Logto an Enterprise SSO (SAML) connector.

Creates a throwaway test application (used only to start a real sign-in),
a SAML Enterprise SSO connector pointed at the lab's mock identity provider
(mock-idp) for the domain corp-demo.example, and turns on single sign-on.
Writes the generated IDs to lab_config.json, which exploit.py reads.

Run inside the lab container:  python3 setup.py
"""
import json
import os
import re
import subprocess
import sys
import time

import requests

BASE = "http://localhost:3001"
ADMIN_BASE = "http://localhost:3002"
IDP = "http://localhost:9091"            # the lab's mock-idp, as seen from here
CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lab_config.json")


def wait_for(what, check, tries=60, delay=5):
    print(f"Waiting for {what} ...", flush=True)
    for _ in range(tries):
        try:
            if check():
                return
        except requests.RequestException:
            pass
        time.sleep(delay)
    sys.exit(f"{what} did not come up. Is the stack running? (docker compose up -d)")


wait_for("Logto (first boot takes 1-2 minutes)",
         lambda: requests.get(f"{BASE}/oidc/.well-known/openid-configuration", timeout=10).ok)
wait_for("mock-idp", lambda: requests.get(f"{IDP}/health", timeout=5).ok, delay=2)

# The Management API's machine-to-machine app is seeded with a random secret;
# read it from Logto's own database.
secret = subprocess.run(
    ["psql", "-h", "logto-db", "-U", "postgres", "-d", "logto", "-tAc",
     "SELECT secret FROM applications WHERE id='m-default';"],
    env=dict(os.environ, PGPASSWORD="p0stgr3s"), capture_output=True, text=True,
).stdout.strip()
if not secret:
    sys.exit("Could not read the Management API secret from Logto's database.")

tok = requests.post(f"{ADMIN_BASE}/oidc/token", timeout=15, data={
    "grant_type": "client_credentials", "client_id": "m-default",
    "client_secret": secret, "resource": "https://default.logto.app/api", "scope": "all",
}).json()["access_token"]
H = {"Authorization": f"Bearer {tok}"}

app = requests.post(f"{BASE}/api/applications", headers=H, timeout=15,
                    json={"name": "lab_test_app", "type": "Traditional"}).json()
requests.patch(f"{BASE}/api/applications/{app['id']}", headers=H, timeout=15, json={
    "oidcClientMetadata": {"redirectUris": ["http://localhost:3001/demo-callback"],
                           "postLogoutRedirectUris": []}}).raise_for_status()

# Old connectors from an earlier setup run would claim the same email domain.
for c in requests.get(f"{BASE}/api/sso-connectors", headers=H, timeout=15).json():
    if c.get("connectorName") == "demo_saml_connector":
        requests.delete(f"{BASE}/api/sso-connectors/{c['id']}", headers=H, timeout=15)

meta = requests.get(f"{IDP}/saml/metadata", timeout=10).text
b64 = re.search(r"<ds:X509Certificate>([^<]+)</ds:X509Certificate>", meta).group(1)
pem = "-----BEGIN CERTIFICATE-----\n" + "\n".join(
    b64[i:i + 64] for i in range(0, len(b64), 64)) + "\n-----END CERTIFICATE-----\n"
conn = requests.post(f"{BASE}/api/sso-connectors", headers=H, timeout=15, json={
    "providerName": "SAML", "connectorName": "demo_saml_connector",
    "domains": ["corp-demo.example"],
    "config": {"signInEndpoint": f"{IDP}/saml/sso", "entityId": "http://mock-idp:9090",
               "x509Certificate": pem},
}).json()
if "id" not in conn:
    sys.exit(f"Could not create the SSO connector: {conn}")
requests.patch(f"{BASE}/api/sign-in-exp", headers=H, timeout=15,
               json={"singleSignOnEnabled": True}).raise_for_status()

with open(CONFIG, "w") as f:
    json.dump({"test_app_client_id": app["id"], "sso_connector_id": conn["id"],
               "m2m_client_secret": secret}, f, indent=2)

print()
print("Ready. Logto has a SAML Enterprise SSO connector, 'demo_saml_connector',")
print("for the email domain corp-demo.example, pointed at an IdP you control.")
print()
print("Open the Admin Console: http://localhost:3002")
print("  First visit: click 'Create account' and make yourself an admin account.")
print("  Then see the connector under Enterprise SSO.")
print("Then open exploit.py and follow the TODOs.")
