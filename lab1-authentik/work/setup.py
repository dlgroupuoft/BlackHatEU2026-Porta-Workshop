#!/usr/bin/env python3
"""Lab 1 setup: configure Authentik to trust exactly one identity provider.

Creates one OIDC source, "attacker_test_idp", pointed at the lab's mock
identity provider (mock-idp). Safe to run again: an existing source is
deleted and recreated.

Run inside the lab container:  python3 setup.py
"""
import sys
import time

import requests

BASE = "http://localhost:9000"
TOKEN = "demo-authentik-bootstrap-api-token"   # bootstrap token from docker-compose.yml
H = {"Authorization": f"Bearer {TOKEN}"}
SLUG = "attacker_test_idp"
IDP = "http://mock-idp:9090"


def wait_for(what, check, tries=80, delay=5):
    print(f"Waiting for {what} ...", flush=True)
    for _ in range(tries):
        try:
            if check():
                return
        except requests.RequestException:
            pass
        time.sleep(delay)
    sys.exit(f"{what} did not come up. Is the stack running? (docker compose up -d)")


def flow_pk(slug):
    r = requests.get(f"{BASE}/api/v3/flows/instances/?slug={slug}", headers=H, timeout=10)
    res = r.json().get("results", [])
    return res[0]["pk"] if res else None


wait_for("Authentik (first boot takes 2-5 minutes)",
         lambda: requests.get(f"{BASE}/api/v3/core/users/me/", headers=H, timeout=10).status_code == 200)
wait_for("mock-idp", lambda: requests.get("http://localhost:9090/health", timeout=5).ok, delay=2)
wait_for("Authentik's default flows",
         lambda: flow_pk("default-source-authentication") and flow_pk("default-source-enrollment"),
         delay=3)

requests.delete(f"{BASE}/api/v3/sources/oauth/{SLUG}/", headers=H, timeout=10)
r = requests.post(f"{BASE}/api/v3/sources/oauth/", headers=H, timeout=15, json={
    "name": SLUG, "slug": SLUG, "provider_type": "openidconnect",
    "consumer_key": "test-client", "consumer_secret": "test-secret",
    "authorization_url": f"{IDP}/authorize",
    "access_token_url": f"{IDP}/token",
    "profile_url": f"{IDP}/userinfo",
    "oidc_well_known_url": f"{IDP}/.well-known/openid-configuration",
    "oidc_jwks_url": f"{IDP}/keys",
    "authentication_flow": flow_pk("default-source-authentication"),
    "enrollment_flow": flow_pk("default-source-enrollment"),
})
if r.status_code != 201:
    sys.exit(f"Could not create the OIDC source: {r.status_code} {r.text[:300]}")

print()
print(f"Ready. Authentik now has one OIDC source, '{SLUG}', that trusts exactly one")
print(f"identity provider: {IDP}")
print()
print("Look at it yourself: http://localhost:9000/if/admin/#/core/sources/attacker_test_idp")
print("  (log in as akadmin / AkAdminDemo2026)")
print("Then open exploit.py and follow the TODOs.")
