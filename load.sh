#!/usr/bin/env bash
# Load all workshop images from the offline bundle (USB stick), no network needed.
#     ./load.sh /path/to/porta-workshop-images-<arch>.tar
# Without an argument it looks for the right bundle for your laptop in this
# folder and in ./offline. Apple Silicon -> arm64, Intel/AMD -> amd64.
set -euo pipefail
cd "$(dirname "$0")"
docker info >/dev/null 2>&1 || { echo "Docker is not running. Start Docker and run this again."; exit 1; }

case "$(docker info --format '{{.Architecture}}')" in
  aarch64|arm64) arch=arm64 ;;
  *)             arch=amd64 ;;
esac
file="${1:-}"
if [ -z "$file" ]; then
  for f in "porta-workshop-images-$arch.tar" "offline/porta-workshop-images-$arch.tar"; do
    [ -f "$f" ] && file="$f" && break
  done
fi
[ -n "$file" ] && [ -f "$file" ] || { echo "Bundle not found. Usage: ./load.sh /path/to/porta-workshop-images-$arch.tar"; exit 1; }
case "$file" in *"-$arch.tar") ;; *) echo "Note: your Docker runs $arch, but $file looks like a different architecture." ;; esac

echo "Loading $file (takes a minute) ..."
docker load -i "$file"
echo
echo "Done. Now run ./start.sh"
