#!/usr/bin/env python3
"""Copy the images in images.json to GHCR and move `latest` once all are verified."""
import json
import pathlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

IMAGES = pathlib.Path(__file__).with_name("images.json")
REGISTRY = "ghcr.io/bierdav/mautrix-mirror/"
REQUIRED = {("linux", "amd64"), ("linux", "arm64")}
# Images handled at once; each one reads its two architectures in parallel.
PARALLEL_IMAGES = 3


def crane(*args):
    return subprocess.check_output(["crane", *args], text=True).strip()


def current_digest(reference):
    digest = crane("digest", reference)
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError(f"Registry returned an invalid digest for {reference}: {digest}")
    return digest


def require_platforms(image):
    manifest = json.loads(crane("manifest", image))
    platforms = {(m.get("platform", {}).get("os"), m.get("platform", {}).get("architecture"))
                 for m in manifest.get("manifests", [])}
    if not REQUIRED <= platforms:
        raise ValueError(f"Image does not contain both supported architectures: {image}")


def validate(image):
    """Download every layer of both architectures and compare its digest."""
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda platform: crane("validate", "--platform", "/".join(platform), "--remote", image),
                      sorted(REQUIRED)))


def copy_tag(name, digest):
    return f"{REGISTRY}{name}:upstream-{digest.removeprefix('sha256:')}"


def offered_digest(name):
    try:
        return current_digest(f"{REGISTRY}{name}:latest")
    except subprocess.CalledProcessError:
        # Not mirrored yet, or a failed lookup: mirroring again is harmless.
        return None


def mirror(name, source):
    """Copy the image the source tag names now; return its digest.

    `latest` only ever moves to a verified copy, so a `latest` that already has
    the source's digest is the record of that check. The source's layers are not
    downloaded separately: the copy fails if one is missing, and the check of the
    copy reads every layer back under the same digests.
    """
    digest = current_digest(source)
    if offered_digest(name) == digest:
        print(f"Unchanged {name}", flush=True)
        return digest
    require_platforms(f"{source}@{digest}")
    destination = copy_tag(name, digest)
    crane("copy", "--jobs", "2", f"{source}@{digest}", destination)
    if current_digest(destination) != digest:
        raise ValueError(f"The copy has another digest than its source: {name}")
    validate(f"{destination}@{digest}")
    print(f"Verified {name} on amd64 and arm64: {digest}", flush=True)
    return digest


def offer(name, digest):
    if offered_digest(name) == digest:
        return
    crane("tag", f"{copy_tag(name, digest)}@{digest}", "latest")
    if current_digest(f"{REGISTRY}{name}:latest") != digest:
        raise ValueError(f"latest does not name the verified copy: {name}")
    print(f"Offered {name}: {digest}", flush=True)


def for_each(function, items):
    """Run function for every image; exit after the last one if any failed."""
    with ThreadPoolExecutor(PARALLEL_IMAGES) as pool:
        futures = {name: pool.submit(function, name, value) for name, value in items.items()}
    results, failed = {}, []
    for name, future in futures.items():
        try:
            results[name] = future.result()
        except Exception as error:
            failed.append(name)
            print(f"FAILED {name}: {error}", file=sys.stderr, flush=True)
    if failed:
        sys.exit(f"Failed: {', '.join(failed)}")
    return results


def main():
    # Move `latest` only after EVERY new image has passed.
    for_each(offer, for_each(mirror, json.loads(IMAGES.read_text())))


if __name__ == "__main__":
    main()
