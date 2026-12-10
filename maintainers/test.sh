#!/usr/bin/env bash
# End-to-end test, exactly as an attendee: fresh clone -> pull.sh -> start.sh -> both labs.
# Uses the published images. Run from anywhere; takes ~10 minutes.
# Ports 9000, 3001, 3002 must be free. Exit code 0 = everything passed.
set -uo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"
REPO_URL="${1:-$SRC}"           # pass the GitHub URL to test what attendees get
T="$(mktemp -d /tmp/porta-workshop-test.XXXX)"
FAILS=0
pass() { echo "PASS  $*"; }
fail() { echo "FAIL  $*"; FAILS=$((FAILS+1)); }

git clone -q "$REPO_URL" "$T/repo" || { echo "clone failed"; exit 1; }
cd "$T/repo"
./pull.sh >/dev/null && pass "pull.sh" || { fail "pull.sh"; exit 1; }
./start.sh >/dev/null 2>&1 && pass "start.sh (both labs running at once)" || { fail "start.sh"; exit 1; }

lab() {
  local dir=$1 url=$2 fill=$3; cd "$T/repo/$dir"
  if docker compose run --rm -T lab python3 setup.py >setup.log 2>&1 \
     || docker compose run --rm -T lab python3 setup.py >>setup.log 2>&1; then pass "$dir setup.py"
  else fail "$dir setup.py"; tail -20 setup.log; fi
  out=$(docker compose run --rm -T lab python3 exploit.py 2>&1)
  if echo "$out" | grep -qi "fill in" && ! echo "$out" | grep -q EXPLOITED; then pass "$dir blank exercise asks for TODOs"
  else fail "$dir blank exercise"; echo "$out" | tail -15; fi
  out=$(docker compose run --rm -T lab python3 solution/exploit.py 2>&1)
  echo "$out" | grep -q EXPLOITED && pass "$dir solution EXPLOITED" || { fail "$dir solution"; echo "$out" | tail -15; }
  sed -i "$fill" work/exploit.py
  out=$(docker compose run --rm -T lab python3 exploit.py 2>&1)
  echo "$out" | grep -q EXPLOITED && pass "$dir filled-in exercise EXPLOITED" || { fail "$dir filled-in exercise"; echo "$out" | tail -15; }
  echo "$out" | grep -A2 "EXPLOITED" | sed 's/^/      /'
  code=$(curl -s -o /dev/null -w '%{http_code}' -L "$url")
  [ "$code" = 200 ] && pass "$dir admin UI $url" || fail "$dir admin UI $url ($code)"
}
lab lab1-authentik http://localhost:9000/if/admin/ \
  's|^FORGED_ISSUER = None|FORGED_ISSUER = "https://evil.example"|; s|^ATTACKER_USERNAME = None.*|ATTACKER_USERNAME = "attacker_test_" + uuid.uuid4().hex[:4]|; s|^ATTACKER_EMAIL = None.*|ATTACKER_EMAIL = "test@evil.example"|'
lab lab2-logto http://localhost:3002/ \
  's|"email": None,|"email": victim_email,|; s|"email_verified": None,|"email_verified": "false",|'

for d in lab1-authentik lab2-logto; do (cd "$T/repo/$d" && docker compose --profile lab down -v >/dev/null 2>&1); done
rm -rf "$T" 2>/dev/null || sudo rm -rf "$T"
[ $FAILS = 0 ] && echo "ALL PASSED" || echo "$FAILS FAILED"
exit $FAILS
