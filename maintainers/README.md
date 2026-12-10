# Maintainers

- `build.sh` builds `porta-workshop-mock-idp` and `porta-workshop-lab` for
  linux/amd64 and linux/arm64 and pushes them to Docker Hub. The lab image
  embeds copies of `lab*/work/` (used only when no checkout is mounted), so
  rebuild after changing an exercise.
- `test.sh [repo-url]` clones the repository (this checkout by default, or the
  GitHub URL), runs `pull.sh`, and runs both labs end to end: setup, the blank
  exercise, the solution, and a filled-in exercise. Every exploit must print
  `EXPLOITED`, which the scripts decide from the broker's own admin API.
- `make-offline-bundle.py [dir]` writes the USB bundles
  `porta-workshop-images-{amd64,arm64}.tar` (~0.9 GB each) plus `SHA256SUMS`,
  straight from the registries (no Docker disk space used). Put both on each
  stick together with a copy of this repository. Rebuild them whenever an
  image tag in `lab*/docker-compose.yml` changes.
