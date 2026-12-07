import hashlib
import io
import json
import struct
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts import update_catalog as updater


class CatalogTests(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        root = Path(fixture.name)
        self.catalog = root / "payloads.json"
        self.payload_id = next(iter(updater.SOURCES))
        self.elf = bytearray(64)
        self.elf[:7] = b"\x7fELF\x02\x01\x01"
        struct.pack_into("<HH", self.elf, 16, 3, 62)
        self.elf = bytes(self.elf) + b"test fixture"
        self.sha256 = hashlib.sha256(self.elf).hexdigest()
        self.releases = {
            repo: [self.release(repo, filename, "v1.0")]
            for repo, filename, *_ in updater.SOURCES.values()
        }
        self.stdout = io.StringIO()
        stack = ExitStack()
        self.addCleanup(stack.close)
        for context in (
            patch.multiple(updater, ROOT=root, CATALOG=self.catalog),
            patch.object(updater, "github_api", side_effect=lambda repo, _: self.releases[repo]),
            patch.object(updater, "urlopen", side_effect=lambda *_args, **_kwargs: io.BytesIO(self.elf)),
            patch.dict("os.environ", {"GITHUB_STEP_SUMMARY": ""}),
            patch("sys.argv", ["update_catalog.py"]),
            redirect_stdout(self.stdout),
            redirect_stderr(io.StringIO()),
        ):
            stack.enter_context(context)

    def release(self, repo, filename, tag):
        return {
            "tag_name": tag,
            "draft": False,
            "prerelease": False,
            "published_at": "2026-12-01T10:00:00Z",
            "assets": [{
                "name": filename,
                "state": "uploaded",
                "size": len(self.elf),
                "digest": f"sha256:{self.sha256}",
                "browser_download_url": updater.asset_url(repo, tag, filename),
            }],
        }

    def test_publishes_upgrade_without_approval(self):
        self.assertEqual(updater.main(), 0)
        repo, filename, *_ = updater.SOURCES[self.payload_id]
        new_elf = self.elf + b"new"
        new_sha256 = hashlib.sha256(new_elf).hexdigest()
        release = self.release(repo, filename, "v2.0")
        asset = release["assets"][0]
        asset.update(size=len(new_elf), digest=f"sha256:{new_sha256}")
        self.releases[repo].append(release)
        self.releases[repo].append(self.release(repo, filename, "v3.0") | {"prerelease": True})
        with patch.object(updater, "urlopen", side_effect=lambda request, **_: io.BytesIO(
            new_elf if request.full_url == asset["browser_download_url"] else self.elf
        )):
            self.assertEqual(updater.main(), 0)
            previous = self.catalog.read_bytes()
            self.assertEqual(updater.main(), 0)
        item = updater.read_json(self.catalog)["payloads"][0]
        self.assertEqual(item["version"], "v2.0")
        self.assertEqual(item["url"], updater.asset_url(repo, "v2.0", filename))
        self.assertEqual(item["checksum"], new_sha256)
        self.assertIn("Catalog unchanged.", self.stdout.getvalue())
        self.assertEqual(self.catalog.read_bytes(), previous)

    def test_failed_release_checks_preserve_previous_entry(self):
        self.assertEqual(updater.main(), 0)
        previous = self.catalog.read_bytes()
        repo, filename, *_ = updater.SOURCES[self.payload_id]
        release = self.release(repo, filename, "v2.0")
        asset = release["assets"][0]
        self.releases[repo].append(release)
        for digest in (None, "sha256:" + "0" * 64):
            with self.subTest(digest=digest), patch.dict(asset, {"digest": digest}):
                self.assertEqual(updater.main(), 0)
                self.assertEqual(self.catalog.read_bytes(), previous)
        for data in (b"not an ELF", self.elf[:-1], self.elf[:-1] + b"!"):
            with (
                self.subTest(data=data),
                patch.object(updater, "urlopen", side_effect=lambda request, **_: io.BytesIO(
                    data if request.full_url == asset["browser_download_url"] else self.elf
                )),
            ):
                self.assertEqual(updater.main(), 0)
                self.assertEqual(self.catalog.read_bytes(), previous)
        self.assertIn("kept v1.0", self.stdout.getvalue())

    def test_failed_source_does_not_block_other_updates(self):
        self.assertEqual(updater.main(), 0)
        first, second = list(updater.SOURCES)[:2]
        for payload_id in (first, second):
            repo, filename, *_ = updater.SOURCES[payload_id]
            release = self.release(repo, filename, "v2.0")
            if payload_id == first:
                release["assets"][0]["digest"] = None
            self.releases[repo].append(release)
        self.assertEqual(updater.main(), 0)
        items = {item["id"]: item for item in updater.read_json(self.catalog)["payloads"]}
        self.assertEqual(items[first]["version"], "v1.0")
        self.assertEqual(items[second]["version"], "v2.0")

    def test_rejects_replacement_at_same_version(self):
        self.assertEqual(updater.main(), 0)
        previous = self.catalog.read_bytes()
        repo = updater.SOURCES[self.payload_id][0]
        self.releases[repo][0]["assets"][0]["digest"] = "sha256:" + "0" * 64
        self.assertEqual(updater.main(), 0)
        self.assertIn("refusing replacement", self.stdout.getvalue())
        self.assertEqual(self.catalog.read_bytes(), previous)

    def test_uses_unified_mvfg_build_from_version_09(self):
        repo, filename, *_ = updater.SOURCES[self.payload_id]
        self.releases[repo] = [
            self.release(repo, "mvfg120.elf", "v0.8"),
            self.release(repo, "auto-mvfg120.elf", "v1.1"),
            self.release(repo, filename, "v0.7"),
        ]
        self.assertEqual(updater.main(), 0)
        item = updater.read_json(self.catalog)["payloads"][0]
        self.assertEqual((item["version"], item["filename"]), ("v0.7", filename))
        self.releases[repo].append(self.release(repo, "mvfg120.elf", "v0.9"))
        self.assertEqual(updater.main(), 0)
        item = updater.read_json(self.catalog)["payloads"][0]
        self.assertEqual((item["version"], item["filename"]), ("v0.9", "mvfg120.elf"))

    def test_adds_new_source_to_existing_catalog(self):
        self.assertEqual(updater.main(), 0)
        previous = updater.read_json(self.catalog)
        new_entry = previous["payloads"].pop()
        self.catalog.write_text(json.dumps(previous), encoding="utf-8")
        with patch("sys.argv", ["update_catalog.py", "--check"]):
            self.assertEqual(updater.main(), 1)
        self.assertEqual(updater.main(), 0)
        self.assertEqual(updater.read_json(self.catalog)["payloads"], previous["payloads"] + [new_entry])

    def test_rejects_downgrade(self):
        repo, filename, *_ = updater.SOURCES[self.payload_id]
        self.releases[repo].append(self.release(repo, filename, "v2.0"))
        self.assertEqual(updater.main(), 0)
        previous = self.catalog.read_bytes()
        self.releases[repo].pop()
        self.assertEqual(updater.main(), 0)
        self.assertIn("refusing downgrade", self.stdout.getvalue())
        self.assertEqual(self.catalog.read_bytes(), previous)

    def test_rejects_invalid_catalog(self):
        self.assertEqual(updater.main(), 0)
        original = self.catalog.read_text(encoding="utf-8")
        for field, value in (("checksum", "invalid"), ("url", "https://example.org/payload.elf")):
            with self.subTest(field=field):
                catalog = json.loads(original)
                catalog["payloads"][0][field] = value
                with self.assertRaises(ValueError):
                    updater.validate(catalog)
        self.catalog.write_text(original.replace('"name":', '"name": "", "name":', 1), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            updater.read_json(self.catalog)


if __name__ == "__main__":
    unittest.main()
