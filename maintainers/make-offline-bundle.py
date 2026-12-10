#!/usr/bin/env python3
"""Build the USB offline bundles: one `docker load`-able tar per architecture
with every image both labs need.

    python3 maintainers/make-offline-bundle.py [output-dir]     (default: ./offline)

Downloads image layers straight from the registries (Registry HTTP API v2)
into a docker-archive tar, verifying each blob's sha256. It needs no Docker
disk space and does not touch local images. Layers stay compressed, so each
bundle is roughly the download size (~1 GB). Attendees load one with ./load.sh.
Python 3 standard library only.
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "offline")
INDEX_TYPES = ("application/vnd.oci.image.index.v1+json",
               "application/vnd.docker.distribution.manifest.list.v2+json")
ACCEPT = ",".join(INDEX_TYPES + ("application/vnd.oci.image.manifest.v1+json",
                                 "application/vnd.docker.distribution.manifest.v2+json"))
_tokens = {}


def parse_ref(ref):
    name, tag = ref.rsplit(":", 1)
    first, _, rest = name.partition("/")
    if "." in first or ":" in first:
        registry, repo = first, rest
    else:
        registry, repo = "docker.io", name
    if registry == "docker.io":
        registry = "registry-1.docker.io"
        if "/" not in repo:
            repo = "library/" + repo
    return registry, repo, tag


def get(registry, repo, path, accept=None):
    url = f"https://{registry}/v2/{repo}/{path}"
    headers = {"Accept": accept} if accept else {}
    if (registry, repo) in _tokens:
        headers["Authorization"] = "Bearer " + _tokens[(registry, repo)]
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60)
    except urllib.error.HTTPError as e:
        if e.code != 401 or (registry, repo) in _tokens:
            raise
        params = dict(re.findall(r'(\w+)="([^"]*)"', e.headers["WWW-Authenticate"]))
        q = f"{params['realm']}?service={params.get('service', '')}&scope=repository:{repo}:pull"
        tok = json.load(urllib.request.urlopen(q, timeout=30))
        _tokens[(registry, repo)] = tok.get("token") or tok["access_token"]
        return get(registry, repo, path, accept)


class Hashing(io.RawIOBase):
    def __init__(self, f):
        self.f, self.h = f, hashlib.sha256()

    def read(self, n=-1):
        b = self.f.read(n)
        self.h.update(b)
        return b


def add_blob(tar, registry, repo, digest, size, arcname, done):
    if arcname in done:
        return
    r = get(registry, repo, f"blobs/{digest}")
    src = Hashing(r)
    info = tarfile.TarInfo(arcname)
    info.size = size
    tar.addfile(info, src)
    if "sha256:" + src.h.hexdigest() != digest:
        sys.exit(f"digest mismatch for {repo} {digest}")
    done.add(arcname)


def images():
    out = set()
    for lab in ("lab1-authentik", "lab2-logto"):
        cfg = os.path.join(ROOT, lab, "docker-compose.yml")
        res = subprocess.run(["docker", "compose", "-f", cfg, "--profile", "lab", "config", "--images"],
                             capture_output=True, text=True, check=True)
        out.update(res.stdout.split())
    return sorted(out)


def bundle(arch, refs):
    path = os.path.join(OUT, f"porta-workshop-images-{arch}.tar")
    manifest, done = [], set()
    with tarfile.open(path + ".part", "w") as tar:
        for ref in refs:
            registry, repo, tag = parse_ref(ref)
            m = json.load(get(registry, repo, f"manifests/{tag}", ACCEPT))
            if m.get("mediaType") in INDEX_TYPES or "manifests" in m:
                d = next(x["digest"] for x in m["manifests"]
                         if x.get("platform", {}).get("os") == "linux"
                         and x.get("platform", {}).get("architecture") == arch)
                m = json.load(get(registry, repo, f"manifests/{d}", ACCEPT))
            cfg = m["config"]
            cfg_name = cfg["digest"].split(":")[1] + ".json"
            add_blob(tar, registry, repo, cfg["digest"], cfg["size"], cfg_name, done)
            layers = []
            for layer in m["layers"]:
                if "zstd" in layer["mediaType"]:
                    sys.exit(f"{ref}: zstd layers are not supported by older docker load")
                name = layer["digest"].split(":")[1] + "/layer.tar"
                add_blob(tar, registry, repo, layer["digest"], layer["size"], name, done)
                layers.append(name)
            manifest.append({"Config": cfg_name, "RepoTags": [ref], "Layers": layers})
            print(f"  {arch} {ref}: {len(layers)} layers", flush=True)
        data = json.dumps(manifest).encode()
        info = tarfile.TarInfo("manifest.json")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    os.replace(path + ".part", path)
    print(f"  -> {path} ({os.path.getsize(path) / 1e9:.2f} GB)", flush=True)
    return path


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    refs = images()
    paths = [bundle(arch, refs) for arch in ("amd64", "arm64")]
    with open(os.path.join(OUT, "SHA256SUMS"), "w") as f:
        for p in paths:
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            f.write(f"{h.hexdigest()}  {os.path.basename(p)}\n")
    print(open(os.path.join(OUT, "SHA256SUMS")).read())
