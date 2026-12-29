#!/usr/bin/env python3
"""Build a schema-2 NextKde Flatpak release manifest from built bundles.

The NextKde app catalog reads this manifest from the GitHub Release and pins
each architecture's bundle digest, OSTree commit, metadata and runtime plan.
Run it after the bundle files have been built with branch `stable`.
"""

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

APP_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*(\.[A-Za-z][A-Za-z0-9_-]*){2,}$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
REVISION_RE = re.compile(r"^[0-9a-f]{40}$")
REF_RE = re.compile(r"^app/([^/]+)/(x86_64|aarch64)/stable$")
RUNTIME_RE = re.compile(r"^runtime/[A-Za-z0-9.\-]+/[A-Za-z0-9_\-]+/[A-Za-z0-9_.\-]+$")


def run(command, **kwargs):
    return subprocess.run(command, check=True, text=True, capture_output=True, **kwargs)


def digest(path):
    sha = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            sha.update(chunk)
    return sha.hexdigest()


def inspect_bundle(path, app_id):
    with tempfile.TemporaryDirectory(prefix="nextopsx-release-repo-") as directory:
        repo = os.path.join(directory, "repo")
        run(["ostree", "init", "--repo", repo, "--mode=archive"])
        run(["flatpak", "build-import-bundle", repo, str(path)])
        refs = run(["ostree", "refs", "--repo", repo, "--list"]).stdout.splitlines()
        if len(refs) != 1:
            raise SystemExit(f"{path}: expected one bundle ref, found {refs!r}")
        ref = refs[0].strip()
        match = REF_RE.match(ref)
        if not match or match.group(1) != app_id:
            raise SystemExit(
                f"{path}: bundle ref {ref!r} is not app/{app_id}/<arch>/stable; "
                "build the bundle with an explicit `stable` branch"
            )
        arch = match.group(2)
        commit = run(["ostree", "rev-parse", "--repo", repo, ref]).stdout.strip()
        if not re.fullmatch(r"[0-9a-f]{64}", commit):
            raise SystemExit(f"{path}: invalid OSTree commit {commit!r}")
        metadata = subprocess.run(
            ["ostree", "cat", "--repo", repo, ref, "metadata"],
            check=True,
            capture_output=True,
        ).stdout
        if not metadata:
            raise SystemExit(f"{path}: bundle has no application metadata")
        size_match = re.fullmatch(
            r"uint64\s+(\d+)",
            run(["ostree", "show", "--repo", repo,
                 "--print-metadata-key=xa.installed-size", ref]).stdout.strip(),
        )
        if not size_match:
            raise SystemExit(f"{path}: bundle has no installed size metadata")
        installed_size = int(size_match.group(1))
        runtime_match = re.search(
            r"(?m)^runtime=(\S+)\s*$", metadata.decode("utf-8", errors="replace")
        )
        if not runtime_match:
            raise SystemExit(f"{path}: application metadata has no runtime")
        runtime_value = runtime_match.group(1)
        runtime_ref = runtime_value if runtime_value.startswith("runtime/") else "runtime/" + runtime_value
        if not RUNTIME_RE.fullmatch(runtime_ref):
            raise SystemExit(f"{path}: invalid runtime ref {runtime_ref!r}")
        if runtime_ref.split("/")[2] != arch:
            raise SystemExit(f"{path}: runtime {runtime_ref!r} does not match bundle arch {arch}")
        return arch, {
            "asset": Path(path).name,
            "ref": ref,
            "commit": commit,
            "sha256": digest(path),
            "size": Path(path).stat().st_size,
            "metadata": base64.b64encode(metadata).decode("ascii"),
            "metadataSha256": hashlib.sha256(metadata).hexdigest(),
            "installedSize": installed_size,
            "runtime": {"ref": runtime_ref},
            "requiredExtensions": [],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-id", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--revision", required=True, help="40-character source commit")
    parser.add_argument("--output", required=True)
    parser.add_argument("bundles", nargs="+", help="Built .flatpak bundles (x86_64 and aarch64)")
    args = parser.parse_args()
    if not APP_ID_RE.fullmatch(args.app_id):
        parser.error(f"invalid app id: {args.app_id}")
    if not VERSION_RE.fullmatch(args.version):
        parser.error(f"invalid release version: {args.version}")
    if not REVISION_RE.fullmatch(args.revision):
        parser.error(f"invalid source revision: {args.revision}")

    for tool in ("flatpak", "ostree"):
        if subprocess.run(["sh", "-c", f"command -v {tool}"], capture_output=True).returncode:
            raise SystemExit(f"missing required tool: {tool}")

    bundles = {}
    for path in args.bundles:
        arch, entry = inspect_bundle(path, args.app_id)
        if arch in bundles:
            raise SystemExit(f"duplicate {arch} bundle: {path}")
        bundles[arch] = entry
    if not bundles:
        raise SystemExit("no Flatpak bundles supplied")

    manifest = {
        "schemaVersion": 2,
        "appId": args.app_id,
        "version": args.version,
        "revision": args.revision,
        "bundles": {arch: bundles[arch] for arch in sorted(bundles)},
    }
    output = Path(args.output)
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {output} ({', '.join(sorted(bundles))})")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        message = error.stderr or error.stdout or str(error)
        print(f"error: {message}", file=sys.stderr)
        sys.exit(1)
