import contextlib
import io
import json
import pathlib
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import mirror

REGISTRY = "ghcr.io/bierdav/mautrix-mirror/"
OLD, NEW = "sha256:" + "1" * 64, "sha256:" + "2" * 64
BOTH = json.dumps({"manifests": [{"platform": {"os": "linux", "architecture": a}} for a in ("amd64", "arm64")]})


def copy_of(name, digest):
    return f"{REGISTRY}{name}:upstream-{digest[7:]}"


class MirrorTest(unittest.TestCase):
    def setUp(self):
        self.upstream, self.latest = {}, {}
        self.corrupt, self.altered = set(), set()
        self.manifest = BOTH
        self.calls = []

    def crane(self, *args):
        self.calls.append(args)
        command, reference = args[0], args[1] if args[0] == "tag" else args[-1]
        name = reference.split("@")[0].rsplit("/", 1)[1].split(":")[0]
        if command == "digest":
            if reference.startswith("example.com/"):
                return self.upstream[name]
            if reference.endswith(":latest"):
                if name not in self.latest:
                    raise subprocess.CalledProcessError(1, args, "MANIFEST_UNKNOWN")
                return self.latest[name]
            return OLD if name in self.altered else "sha256:" + reference.rsplit("upstream-", 1)[1]
        if command == "manifest":
            return self.manifest
        if command == "validate" and name in self.corrupt:
            raise subprocess.CalledProcessError(1, args, "layer checksum mismatch")
        if command == "tag":
            self.latest[name] = reference.rsplit("@", 1)[1]
        return ""

    def run_main(self):
        with tempfile.TemporaryDirectory() as directory:
            images = pathlib.Path(directory) / "images.json"
            images.write_text(json.dumps({n: f"example.com/{n}:stable" for n in self.upstream}))
            with patch.object(mirror, "IMAGES", images), patch.object(mirror, "crane", side_effect=self.crane), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                mirror.main()

    def commands(self, name):
        return [c for c in self.calls if c[0] == name]

    def test_new_image_is_offered_after_both_architectures_were_read(self):
        self.upstream, self.latest = {"same": OLD, "new": NEW}, {"same": OLD, "new": OLD}
        self.run_main()
        self.assertEqual(self.latest, {"same": OLD, "new": NEW})
        self.assertEqual([c[-2:] for c in self.commands("copy")], [(f"example.com/new:stable@{NEW}", copy_of("new", NEW))])
        self.assertEqual({c[2] for c in self.commands("validate")}, {"linux/amd64", "linux/arm64"})
        self.assertEqual({c[-1] for c in self.commands("validate")}, {f"{copy_of('new', NEW)}@{NEW}"})
        self.assertFalse([c for c in self.commands("validate") if "--fast" in c])
        self.assertGreater(self.calls.index(self.commands("tag")[0]),
                           max(i for i, c in enumerate(self.calls) if c[0] == "validate"))

    def test_first_run_offers_every_image(self):
        self.upstream = {"first": NEW, "second": OLD}
        self.run_main()
        self.assertEqual(self.latest, self.upstream)

    def test_nothing_new_copies_and_moves_nothing(self):
        self.upstream = self.latest = {"same": OLD}
        self.run_main()
        self.assertEqual(self.commands("copy") + self.commands("validate") + self.commands("tag"), [])

    def assert_everything_held_back(self):
        self.upstream, self.latest = {"good": NEW, "bad": NEW}, {"good": OLD, "bad": OLD}
        with self.assertRaises(SystemExit) as stopped:
            self.run_main()
        self.assertIn("bad", stopped.exception.code)
        self.assertEqual(self.latest, {"good": OLD, "bad": OLD})
        self.assertEqual(self.commands("tag"), [])

    def test_corrupt_layer_holds_every_image_back(self):
        self.corrupt = {"bad"}
        self.assert_everything_held_back()

    def test_copy_with_another_digest_holds_every_image_back(self):
        self.altered = {"bad"}
        self.assert_everything_held_back()

    def test_missing_architecture_is_not_copied(self):
        self.manifest = json.dumps({"manifests": [{"platform": {"os": "linux", "architecture": "amd64"}}]})
        self.assert_everything_held_back()
        self.assertEqual(self.commands("copy"), [])

    def test_only_latest_is_ever_overwritten(self):
        self.upstream, self.latest = {"new": NEW}, {"new": OLD}
        self.run_main()
        self.assertEqual({c[-1] for c in self.commands("tag")}, {"latest"})
        self.assertTrue(all(re.search(r":upstream-[0-9a-f]{64}$", c[-1]) for c in self.commands("copy")))


if __name__ == "__main__":
    unittest.main()
