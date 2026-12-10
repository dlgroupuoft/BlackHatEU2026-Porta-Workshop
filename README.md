# PORTA Workshop — Black Hat Europe 2026

Exploit two real bugs in identity brokers yourself, on your own laptop.

An identity broker (Keycloak, Authentik, Logto, Zitadel, ...) sits between
identity providers and your applications: it accepts a login from an upstream
identity provider (IdP) and turns it into a session for every app behind it.
One broker bug therefore affects every downstream app. Both bugs in this
workshop were found by [PORTA](https://github.com/dlgroupuoft/PORTA),
our open-source broker fuzzer.

| Lab | Broker | Bug |
|---|---|---|
| 1 | Authentik 2026.2.1 | A token from an issuer the admin never configured is accepted (AK-3) |
| 2 | Logto 1.37.1 | Account takeover through an unverified SSO email (CVE-2026-15611) |

## Get the labs running

You need Docker (Docker Desktop on macOS/Windows, Docker Engine with the
compose plugin on Linux), about 5 GB of free disk and ideally 8 GB of RAM.
Intel/AMD and Apple Silicon both work. Check: `docker run hello-world`.

The labs need about 1 GB of container images (3 GB on disk once unpacked).
Pick whichever applies to you:

**A. Before the workshop, at home or at the hotel (best)**

```bash
git clone https://github.com/dlgroupuoft/BlackHatEU2026-Porta-Workshop.git
cd BlackHatEU2026-Porta-Workshop
./pull.sh
```

Then at the workshop, run `./start.sh` (no download needed).

**B. At the workshop, from a USB stick (fast, no network)**

Grab a stick from us. It has this repository and one image bundle per chip:
`porta-workshop-images-arm64.tar` for Apple Silicon (M1–M4),
`porta-workshop-images-amd64.tar` for Intel/AMD.

```bash
cd BlackHatEU2026-Porta-Workshop          # copied from the stick
./load.sh /path/to/porta-workshop-images-<arm64|amd64>.tar
./start.sh
```

**C. At the workshop, over the network**

```bash
git clone https://github.com/dlgroupuoft/BlackHatEU2026-Porta-Workshop.git
cd BlackHatEU2026-Porta-Workshop
docker login        # free Docker Hub account; see the note below
./start.sh
```

`./start.sh` downloads whatever is missing and starts both labs, Lab 1 first,
so Authentik (which needs 2–5 minutes to boot) is starting while Lab 2 is
still downloading.

Why `docker login`: Docker Hub allows 100 anonymous image pulls per hour per
IP address, and everyone on the conference Wi-Fi shares one address. Logged
in, your pulls count against your own account instead.

No git? Download the ZIP from the green "Code" button and unzip it. On
Windows, run the scripts from WSL or Git Bash.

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
| 0–5 | Get the labs running (above), while we introduce identity brokers |
| 5–8 | Why one broker bug reaches every app |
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

- **`toomanyrequests` while downloading**: Docker Hub's anonymous limit for
  the shared Wi-Fi address. Run `docker login`, or ask us for a USB stick,
  then run `./start.sh` again.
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
pull.sh           download all images (before the workshop)
load.sh           load all images from the USB bundle instead
start.sh          get missing images and start both labs
```

## Responsible use

Run these exploits only against the lab containers in this repository or
systems you are authorized to test. Both issues were reported to the vendors
through coordinated disclosure (from 2026-03-04; Logto via CERT/CC VU#492466).
