# PORTA Workshop — Black Hat Europe 2026

Exploit two real bugs in identity brokers yourself, on your own laptop.

An identity broker (Keycloak, Authentik, Logto, Zitadel, ...) sits between
identity providers and your applications: it accepts a login from an upstream
identity provider (IdP) and turns it into a session for every app behind it.
One broker bug therefore affects every downstream app. Both bugs in this
workshop were found by [PORTA](https://github.com/Android-Login-Analysis/PORTA),
our open-source broker fuzzer.

| Lab | Broker | Bug |
|---|---|---|
| 1 | Authentik 2026.2.1 | A token from an issuer the admin never configured is accepted (AK-3) |
| 2 | Logto 1.37.1 | Account takeover through an unverified SSO email (CVE-2026-15611) |

## Before the workshop (do this at home or at the hotel)

You need Docker (Docker Desktop on macOS/Windows, Docker Engine with the
compose plugin on Linux), about 5 GB of free disk and ideally 8 GB of RAM.
Intel/AMD and Apple Silicon both work. Check: `docker run hello-world`.

```bash
git clone https://github.com/dlgroupuoft/BlackHatEU2026-Porta-Workshop.git
cd BlackHatEU2026-Porta-Workshop
./pull.sh          # downloads about 3 GB of container images
```

No git? Download the ZIP from the green "Code" button, unzip it, and run
`./pull.sh` inside it. On Windows, use WSL or Git Bash, or run
`docker compose --profile lab pull` inside `lab1-authentik` and `lab2-logto`.

After this, everything runs offline.

## First thing at the workshop: start both labs

Authentik needs 2–5 minutes to boot the first time, so start it right away:

```bash
cd lab1-authentik && docker compose up -d && cd ..
cd lab2-logto     && docker compose up -d && cd ..
```

## Lab 1 — Authentik: an issuer nobody configured

Authentik has one OIDC source that trusts exactly one IdP. You control that
IdP's signing key. A broker should accept a token only if it is signed by the
right key **and** issued by the IdP it trusts. Does Authentik check both?

```bash
cd lab1-authentik
docker compose run --rm lab python3 setup.py      # creates the OIDC source
docker compose run --rm lab python3 exploit.py    # step 1 works, step 2 asks for your input
```

Open `lab1-authentik/work/exploit.py` in your editor, fill in the TODOs
(a forged issuer, and the account you want), and run `exploit.py` again.

See it in the product: http://localhost:9000/if/admin/#/identity/users —
log in as `akadmin` / `AkAdminDemo2026`, then click **Root** under User folders.

## Lab 2 — Logto: whose account did you just log in to?

Logto has a SAML Enterprise SSO connector for `corp-demo.example`, and you
control the IdP behind it. The script creates a victim with a real password.
Linking an SSO login to an existing account by email is only safe if the IdP
vouches for that email (`email_verified`). Logto's OIDC connector checks this.
Does the SAML one?

```bash
cd lab2-logto
docker compose run --rm lab python3 setup.py      # creates the SSO connector
docker compose run --rm lab python3 exploit.py    # creates a victim, asks for your input
```

Open `lab2-logto/work/exploit.py`, fill in the TODO in `attacker_assertion()`,
and run it again.

See it in the product: http://localhost:3002 (first visit: click
**Create account** to make an admin), then User management → the victim →
Enterprise connections. `exploit.py` prints the direct link.

## Stuck?

Each lab has an answer: `docker compose run --rm lab python3 solution/exploit.py`.
A shell inside the lab container: `docker compose run --rm lab`.

## Agenda (40 minutes)

| Time | |
|---|---|
| 0–3 | Start both labs (above) |
| 3–8 | What identity brokers are, and why one bug reaches every app |
| 8–11 | Bug 1, shown live |
| 11–19 | **Lab 1, hands-on** |
| 19–21 | Why it works, and how PORTA found it |
| 21–24 | Bug 2, shown live |
| 24–32 | **Lab 2, hands-on** |
| 32–34 | Why it works: the OIDC path checks `email_verified`, the SAML path does not |
| 34–38 | PORTA live: testing a broker |
| 38–40 | Questions |

Not finished in time? The labs keep working after the session.

## Troubleshooting

- **`port is already allocated`**: something on your laptop uses port 9000
  (Lab 1) or 3001/3002 (Lab 2). Stop it, or run one lab at a time.
- **Lab 1 `setup.py` keeps waiting**: Authentik is still booting; it waits up
  to ~6 minutes by itself. Check with `docker compose logs server`.
- **Little RAM**: run one lab at a time (`docker compose down` in the other).
- **Start over**: `docker compose --profile lab down -v` in the lab folder,
  then `docker compose up -d` and `setup.py` again. `git checkout -- work/`
  restores the exercise file.
- **Clean up after the workshop**: `docker compose --profile lab down -v` in
  both lab folders.

## How the labs work

Each lab folder is one Docker Compose project: the real, unmodified broker
(official image, pinned version), its database, a small mock identity
provider you control (`images/mock-idp`), and a `lab` container that runs the
scripts. The lab container forwards its own `localhost:9000` (Lab 1) or
`localhost:3001`, `3002` and `9091` (Lab 2) to the other containers, so the
scripts use the same URLs you open in your browser. Your `work/` folder is
mounted into it, so edits you make on your laptop take effect immediately.

```
lab1-authentik/   docker-compose.yml, work/ (setup.py, exploit.py, solution/)
lab2-logto/       docker-compose.yml, work/ (setup.py, exploit.py, solution/)
images/           sources of the two images we publish (mock-idp, lab)
maintainers/      build/publish and end-to-end test scripts
pull.sh           one-time download
```

## Responsible use

Run these exploits only against the lab containers in this repository or
systems you are authorized to test. Both issues were reported to the vendors
through coordinated disclosure (from 2026-03-04; Logto via CERT/CC VU#492466).
