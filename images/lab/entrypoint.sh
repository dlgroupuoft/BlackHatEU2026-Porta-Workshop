#!/bin/sh
# Lab container entrypoint.
#  1. Forward localhost ports to the target containers (FORWARDS="lport:host:port ..."),
#     so every script uses the same http://localhost:... URLs an attendee
#     sees in their own browser.
#  2. On first run, copy this lab's exercise files into /work, which is a
#     folder on the attendee's laptop, so they can edit them in their own editor.
set -e

for f in ${FORWARDS:-}; do
  lport=${f%%:*}; target=${f#*:}
  socat TCP-LISTEN:${lport},bind=127.0.0.1,fork,reuseaddr TCP:${target} >/dev/null 2>&1 &
done

if [ -n "${LAB:-}" ] && [ -d "/opt/lab/${LAB}" ] && [ ! -e /work/exploit.py ]; then
  cp -r "/opt/lab/${LAB}/." /work/
  chmod -R a+rwX /work
fi

sleep 0.3
exec "$@"
