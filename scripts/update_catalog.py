#!/usr/bin/env python3
"""Discover upstream releases and publish verified PS5 ELF assets."""

import argparse
import hashlib
import json
import os
import re
import struct
import sys
import tempfile
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "payloads.json"
CATALOG_NAME = "PS5 FAT Digital - FW 13.60"
TAG = re.compile(r"v[0-9]+(?:\.[0-9]+){1,3}")
SHA256 = re.compile(r"[0-9a-f]{64}")
MAX_ASSET_BYTES = 64 * 1024 * 1024
SOURCES = {
    "ps5-mvfg-base": (
        "Swordpdf/ps5-mvfg", "baseps5.elf", "ps5-mvfg (Base PS5)",
        "Frame Generation", "Standalone Base PS5 build for GTA VI PPSA38500. See upstream requirements.",
    ),
    "lpz-framegen": (
        "Lilpez/LPZ-Framegen", "lpz_framegen.elf", "LPZ-Framegen",
        "Frame Generation", "GTA VI frame generation on Base PS5. See release notes and catalog README for limitations.",
    ),
    "vi-patch": (
        "ZiZc3/VI-Patch", "vi-patch.elf", "VI-Patch",
        "Game Patches", "GTA VI PPSA38500 patches. See catalog README for Custom Radio compatibility.",
    ),
    "kstuff-ng": (
        "EchoStretch/kstuff-ng", "kstuff.elf", "kstuff-ng",
        "System", "Upstream beta. See catalog README for firmware compatibility and reported regressions.",
    ),
    "garlic-savemgr": (
        "earthonion/garlic-savemgr", "garlic-savemgr.elf", "Garlic SaveMgr",
        "Save Management", "PS5 save manager with a local web UI. See catalog README for firmware and USB caveats.",
    ),
    "nexhen-ps5": (
        "ItsJokerZz/nexHEN", "nexHEN-PS5.elf", "nexHEN (PS5)",
        "System", "Homebrew enabler with a native toolbox and plugin support for PS5.",
    ),
}


def version(tag):
    parts = tuple(map(int, tag[1:].split(".")))
    return parts + (0,) * (4 - len(parts))


def asset_url(repo, tag, filename):
    return f"https://github.com/{repo}/releases/download/{tag}/{filename}"


def asset_filenames(payload_id, tag):
    filename = SOURCES[payload_id][1]
    if payload_id == "ps5-mvfg-base" and version(tag) >= version("v0.9"):
        # v0.9 unified the standalone Base and Pro builds under mvfg120.elf.
        return (filename, "mvfg120.elf")
    return (filename,)


def entry(payload_id, tag, checksum, published, filename):
    repo, _, name, category, description = SOURCES[payload_id]
    return {
        "id": payload_id,
        "name": name,
        "filename": filename,
        "url": asset_url(repo, tag, filename),
        "version": tag,
        "last_update": published,
        "description": description,
        "category": category,
        "checksum": checksum,
        "author": repo.split("/")[0],
        "source": f"https://github.com/{repo}",
    }


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def validate(catalog, *, require_all=True):
    if not isinstance(catalog, dict) or set(catalog) != {"name", "payloads"}:
        raise ValueError("Expected the PLDMGR name and payloads wrapper")
    if catalog["name"] != CATALOG_NAME or not isinstance(catalog["payloads"], list):
        raise ValueError("Invalid catalog name or payloads array")

    seen = set()
    for item in catalog["payloads"]:
        if not isinstance(item, dict) or not all(isinstance(value, str) for value in item.values()):
            raise ValueError("Payload fields must be strings")
        payload_id = item.get("id")
        if payload_id not in SOURCES or payload_id in seen:
            raise ValueError(f"Unknown or duplicate payload ID: {payload_id}")
        seen.add(payload_id)
        tag = item.get("version", "")
        checksum = item.get("checksum", "")
        published = item.get("last_update", "")
        if not TAG.fullmatch(tag) or not SHA256.fullmatch(checksum):
            raise ValueError(f"{payload_id}: invalid version or SHA-256")
        if date.fromisoformat(published).isoformat() != published:
            raise ValueError(f"{payload_id}: last_update must be YYYY-MM-DD")
        filename = item.get("filename")
        if filename not in asset_filenames(payload_id, tag):
            raise ValueError(f"{payload_id}: unexpected ELF filename for {tag}")
        expected = entry(payload_id, tag, checksum, published, filename)
        required = {"id", "name", "filename", "url", "version", "last_update", "checksum", "source"}
        if item.keys() != expected.keys() or any(item[key] != expected[key] for key in required):
            raise ValueError(f"{payload_id}: fields or official release URL do not match")
    if require_all and seen != set(SOURCES):
        raise ValueError("Catalog must contain all configured payloads")


def github_api(repo, endpoint):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "PS5-Payloads",
    }
    if token := os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = Request(f"https://api.github.com/repos/{repo}/releases{endpoint}", headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def official_asset(release, repo, filename, tag):
    if release["tag_name"] != tag or release["draft"] or release["prerelease"]:
        raise ValueError(f"{repo} {tag}: expected an official non-draft, non-prerelease release")
    assets = [asset for asset in release["assets"] if asset["name"] == filename]
    if len(assets) != 1:
        raise ValueError(f"{repo} {tag}: expected exactly one uploaded {filename}")
    asset = assets[0]
    if asset["state"] != "uploaded" or asset["browser_download_url"] != asset_url(repo, tag, filename):
        raise ValueError(f"{repo} {tag}: unexpected asset state or URL")
    return asset


def asset_checksum(asset):
    digest = asset.get("digest") or ""
    checksum = digest.removeprefix("sha256:")
    if digest == checksum or not SHA256.fullmatch(checksum):
        raise ValueError(f"{asset['name']}: missing or invalid GitHub SHA-256 digest")
    return checksum


def verify_asset(asset, checksum):
    filename = asset["name"]
    declared_size = asset["size"]
    if not 64 <= declared_size <= MAX_ASSET_BYTES:
        raise ValueError(f"{filename}: unexpected asset size")

    digest = hashlib.sha256()
    request = Request(asset["browser_download_url"], headers={"User-Agent": "PS5-Payloads"})
    with urlopen(request, timeout=30) as response:
        header = response.read(64)
        if (
            len(header) != 64
            or header[:7] != b"\x7fELF\x02\x01\x01"
            or struct.unpack_from("<HH", header, 16) not in ((2, 62), (3, 62))
        ):
            raise ValueError(f"{filename}: expected a 64-bit little-endian x86-64 executable ELF")
        digest.update(header)
        size = len(header)
        while chunk := response.read(1024 * 1024):
            size += len(chunk)
            if size > declared_size:
                raise ValueError(f"{filename}: download exceeds the GitHub asset size")
            digest.update(chunk)
    if size != declared_size or digest.hexdigest() != checksum:
        raise ValueError(f"{filename}: downloaded bytes differ from the GitHub asset digest or size")
    return digest.hexdigest()


def latest_asset(payload_id, repo):
    releases = github_api(repo, "?per_page=30")
    candidates = (
        release for release in releases
        if not release["draft"] and not release["prerelease"] and TAG.fullmatch(release["tag_name"])
    )
    for release in sorted(candidates, key=lambda release: version(release["tag_name"]), reverse=True):
        tag = release["tag_name"]
        names = {asset["name"] for asset in release["assets"]}
        for filename in asset_filenames(payload_id, tag):
            if filename in names:
                return release, official_asset(release, repo, filename, tag)
    raise ValueError("no published release with the expected ELF found")


def update_entry(payload_id, repo, old):
    release, asset = latest_asset(payload_id, repo)
    tag = release["tag_name"]
    if old and version(tag) < version(old["version"]):
        raise ValueError(f"refusing downgrade to {tag}")
    checksum = asset_checksum(asset)
    if old and version(tag) == version(old["version"]) and (
        tag != old["version"] or checksum != old["checksum"] or asset["name"] != old["filename"]
    ):
        raise ValueError(f"refusing replacement of published version {old['version']}")
    verified = verify_asset(asset, checksum)
    return entry(payload_id, tag, verified, release["published_at"][:10], asset["name"])


def update(current):
    entries = []
    summary = []
    for payload_id, (repo, *_) in SOURCES.items():
        old = current.get(payload_id)
        try:
            item = update_entry(payload_id, repo, old)
        except (ValueError, KeyError, TypeError, OSError) as error:
            if old is None:
                raise ValueError(f"{repo}: {error}") from error
            item = old
            status = f"kept {old['version']}: {error}"
        else:
            status = f"verified {item['version']} ({item['filename']})"
            if old is None or old["version"] != item["version"]:
                status += " — new catalog version"
        entries.append(item)
        summary.append(f"- {repo}: {status}")

    report = "\n".join(summary)
    print(report)
    if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(f"### Upstream release checks\n\n{report}\n")
    return {"name": CATALOG_NAME, "payloads": entries}


def write_catalog(catalog):
    contents = json.dumps(catalog, ensure_ascii=False, indent=2) + "\n"
    if CATALOG.exists() and CATALOG.read_text(encoding="utf-8") == contents:
        print("Catalog unchanged.")
        return
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ROOT, delete=False) as handle:
        temporary_path = Path(handle.name)
        try:
            handle.write(contents)
            handle.close()
            temporary_path.chmod(0o644)
            temporary_path.replace(CATALOG)
        finally:
            temporary_path.unlink(missing_ok=True)
    print("Catalog updated.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate the local catalog without networking")
    args = parser.parse_args()
    try:
        current = {}
        if CATALOG.exists() or args.check:
            catalog = read_json(CATALOG)
            validate(catalog, require_all=args.check)
            current = {item["id"]: item for item in catalog["payloads"]}
        if args.check:
            print("Valid PLDMGR catalog.")
            return 0
        result = update(current)
        validate(result)
        write_catalog(result)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(f"Catalog check failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
