#!/usr/bin/env bash
# Build and push both workshop images for linux/amd64 + linux/arm64.
#   docker login -u <user>         (Docker Hub token with Read & Write)
#   maintainers/build.sh           -> docker.io/jasonzhou1/...:1.0
#   PORTA_NS=localhost:5000/test maintainers/build.sh   (local test registry)
# One-time builder setup on an amd64 Linux host:
#   sudo apt-get install -y qemu-user-static binfmt-support
#   docker buildx create --name porta-multi --driver docker-container \
#       --driver-opt network=host
# If you change the tag, change it in both lab*/docker-compose.yml too.
set -euo pipefail
cd "$(dirname "$0")/.."
NS="${PORTA_NS:-docker.io/jasonzhou1}"
TAG="1.0"
docker buildx build --builder porta-multi --platform linux/amd64,linux/arm64 \
  -t "$NS/porta-workshop-mock-idp:$TAG" --push images/mock-idp
docker buildx build --builder porta-multi --platform linux/amd64,linux/arm64 \
  -f images/lab/Dockerfile -t "$NS/porta-workshop-lab:$TAG" --push .
