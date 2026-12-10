#!/usr/bin/env bash
# PORTA workshop, Black Hat Europe 2026: one-time download.
#
# Run BEFORE the workshop, on a good connection (about 3 GB):
#     ./pull.sh
# Inside a checkout of this repository it downloads every container image the
# two labs need. Run on its own (no checkout), it first downloads the
# repository from GitHub into ./BlackHatEU2026-Porta-Workshop.
# After this the labs work offline. Needs only Docker (Docker Desktop on
# macOS/Windows, Docker Engine + compose plugin on Linux), Intel/AMD or
# Apple Silicon. On Windows, run it from WSL or Git Bash, or run
# "docker compose --profile lab pull" in each lab folder.
set -euo pipefail

REPO="dlgroupuoft/BlackHatEU2026-Porta-Workshop"
say() { printf '\n== %s\n' "$*"; }

say "Checking Docker"
docker info >/dev/null 2>&1 || { echo "Docker is not running. Start Docker and run this again."; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "'docker compose' is missing. Install Docker Compose v2."; exit 1; }
echo "OK: $(docker version --format '{{.Server.Os}}/{{.Server.Arch}}, Docker {{.Server.Version}}')"

ROOT="$(cd "$(dirname "$0")" && pwd)"
if [ ! -f "$ROOT/lab1-authentik/docker-compose.yml" ]; then
  say "Downloading the workshop repository"
  ROOT="$PWD/BlackHatEU2026-Porta-Workshop"
  mkdir -p "$ROOT"
  curl -fsSL "https://github.com/$REPO/archive/refs/heads/main.tar.gz" | tar -xz --strip-components=1 -C "$ROOT"
  echo "Saved to $ROOT"
fi

say "Downloading images (about 3 GB; this is the slow part)"
for lab in lab1-authentik lab2-logto; do
  (cd "$ROOT/$lab" && docker compose --profile lab pull)
done

say "Done"
echo "You are ready. Open $ROOT/README.md - see you at the workshop."
