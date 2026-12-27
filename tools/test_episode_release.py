"""Offline release and daily sync regression checks. No network or repository writes."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import episode_release as release
from tools import push_materials as sync


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ep = Path(tmp.name).resolve() / "episodes/02-walk"
        (self.ep / "layers").mkdir(parents=True)
        (self.ep / "plates").mkdir()
        self.plate = self.ep / "plates/animation.mp4"
        self.plate.write_bytes(b"silent plate")
        self.a = self.ep / "layers/a.png"
        self.b = self.ep / "layers/b.png"
        self.a.write_bytes(b"overlay")
        self.b.write_bytes(self.a.read_bytes())
        (self.ep / "layers/unlisted.png").write_bytes(b"unapproved")
        release.write_json(
            self.ep / release.INDEX, [{"file": p.name} for p in (self.a, self.b)]
        )
        self.final = self.ep / "release"

    def freeze(self, version="v1"):
        with patch.object(release, "check_plate"):
            release.freeze(self.ep, version, "animation.mp4")

    def test_only_referenced_unique_files_and_restore(self):
        self.freeze()
        (self.final / ".DS_Store").write_bytes(b"desktop settings")
        self.assertEqual(
            list((self.final / "layers").glob("*.png")), [self.final / "layers/a.png"]
        )
        for path in (self.a, self.b, self.plate, self.ep / release.INDEX):
            path.unlink()
        release.restore(self.ep, True)
        self.assertFalse(self.plate.exists())
        self.assertEqual(self.b.read_bytes(), self.a.read_bytes())
        release.restore(self.ep)
        self.assertEqual(self.plate.read_bytes(), b"silent plate")
        self.b.write_bytes(b"work in progress")
        with self.assertRaises(ValueError):
            release.restore(self.ep)
        self.assertEqual(self.b.read_bytes(), b"work in progress")

    def test_corrupt_release_cannot_be_restored(self):
        self.freeze()
        self.a.unlink()
        (self.final / "layers/a.png").write_bytes(b"modified")
        with self.assertRaises(ValueError):
            release.restore(self.ep)
        self.assertFalse(self.a.exists())

    def test_revision_preserves_previous_files(self):
        self.freeze()
        self.a.write_bytes(b"changed overlay")
        with self.assertRaises(ValueError):
            self.freeze()
        self.freeze("v2")
        self.assertEqual(release.verify(self.final)["version"], "v2")
        self.assertEqual(release.verify(self.ep / "cache/archives/v1")["version"], "v1")

    def test_invalid_paths_and_audio(self):
        with (
            patch.object(
                release.subprocess,
                "check_output",
                return_value=json.dumps(
                    {"streams": [{"codec_type": "video"}, {"codec_type": "audio"}]}
                ).encode(),
            ),
            self.assertRaises(ValueError),
        ):
            release.freeze(self.ep, "v1", "animation.mp4")
        release.write_json(self.ep / release.INDEX, [{"file": "../private.png"}])
        with self.assertRaises(ValueError):
            self.freeze()
        self.assertFalse(self.final.exists())

    def test_daily_push_denies_working_materials(self):
        for relative in [
            "layers/strips.json",
            "layers/a.png",
            "plates/animation.mp4",
            "video/episode.mp4",
            "cache/story.txt",
            "audio/raw/01.wav",
            "audio/试戏/test.mp3",
        ]:
            name = "episodes/02-walk/" + relative
            with (
                self.subTest(name=name),
                patch.object(
                    sync, "git", return_value=f":000000 100644 a b A\0{name}\0"
                ),
                self.assertRaises(ValueError),
            ):
                sync.check_commit("abc")
        with (
            patch.object(sync, "git", side_effect=["daily update", '{"version":"v1"}']),
            self.assertRaisesRegex(ValueError, "Episode-Release"),
        ):
            sync.check_release("abc", "02-walk")

    def test_reject_reused_release_version(self):
        manifest = '{"format":1,"version":"v1"}'
        with (
            patch.object(
                sync,
                "git",
                side_effect=[
                    "Episode-Release: 02-walk v1",
                    manifest,
                    "exists",
                    manifest,
                ],
            ),
            self.assertRaisesRegex(ValueError, "递增版本"),
        ):
            sync.check_release("abc", "02-walk")


if __name__ == "__main__":
    unittest.main()
