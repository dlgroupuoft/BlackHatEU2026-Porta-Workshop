#!/usr/bin/env bash
# At the workshop: get both labs running, Lab 1 first.
#     ./start.sh
# Downloads whatever images are still missing (about 1 GB if you have none),
# then starts the lab, so Authentik is already booting while Lab 2 downloads.
# Images already on your laptop (from ./pull.sh or the USB stick) are reused.
set -euo pipefail
cd "$(dirname "$0")"
docker info >/dev/null 2>&1 || { echo "Docker is not running. Start Docker and run this again."; exit 1; }

for lab in lab1-authentik lab2-logto; do
  printf '\n== %s: getting images\n' "$lab"
  (cd "$lab" && docker compose --profile lab pull --quiet --ignore-pull-failures 2>&1 | grep -v -i "warn" || true)
  missing=$(cd "$lab" && for i in $(docker compose --profile lab config --images); do docker image inspect "$i" >/dev/null 2>&1 || echo "$i"; done)
  if [ -n "$missing" ]; then
    echo "Still missing (download failed):"; echo "$missing"
    echo "If you see 'toomanyrequests': run 'docker login' (free Docker Hub account) or use the USB stick, then run ./start.sh again."
    exit 1
  fi
  printf '== %s: starting\n' "$lab"
  (cd "$lab" && docker compose up -d --pull never)
done

printf '\nBoth labs are starting. Authentik (Lab 1) needs a few minutes to boot;\n'
printf 'its setup.py waits for it. Continue with Lab 1 in README.md.\n'
