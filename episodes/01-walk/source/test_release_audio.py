"""Offline regression checks against the approved v4 PCM and picture inputs."""

import hashlib
import json
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

import captions
from exposures import span
from mix_readings import AUDIO, DELIVERY, EP, dialogue, final_tracks, write_track
from timeline import CUES


class ReleaseTests(unittest.TestCase):
    def test_approved_audio(self):
        # Hash PCM, not container headers. This also catches double processing,
        # accidental four-channel downmixes and a swap to the alternate ending.
        expected = {
            "mom-reading": "dd6e540a1cc1fe8c4d4fa20ca2df4240fca46127574bedab5158140ca1c56683",
            "boy-dialogue": "c7f8029bb15afa2679e4fc5c4ae053271e0c3d218e52eb2dc4c38ec65f5fb76c",
            "park": "a08184801f7ec595de47305832de1e36ddf11dfff917faba222b5ad608fe6333",
            "fx-only": "43e0a58bf532ba00f212b708b7cb094870331d82982cc5f3582780b5591debbd",
            "mix": "8175ea1fb4bec4c37349aee79afc7deed2a99e2c117ca4a5e0b5ce9c70e160e1",
        }
        with TemporaryDirectory() as temp:
            tracks = final_tracks(dialogue())
            for name, digest in expected.items():
                write_track(Path(temp), name, tracks[name])
                with wave.open(str(Path(temp) / (name + ".wav"))) as source:
                    self.assertEqual(source.getnframes(), DELIVERY)
                    raw = source.readframes(DELIVERY)
                self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, name)

    def test_locked_picture(self):
        for file, digest in (
            (
                "mouth.json",
                "278e3d9c81ab722b561b2413cebb3ceac51a8ea6a74b15701ce8c5430660e407",
            ),
            (
                "mom-mouth.json",
                "732051466a6fe35c82d1396c0b6601756fa9807fe426b7b9afabe6faee398c96",
            ),
        ):
            self.assertEqual(
                hashlib.sha256((AUDIO / file).read_bytes()).hexdigest(), digest
            )
        self.assertEqual(span(231, 257), range(384, 428))

    def test_spoken_words_and_cards(self):
        self.assertEqual(CUES[6][3], "然后又是 Life Mem，")
        self.assertEqual(CUES[9][3], "不要这么半途而废。")
        self.assertEqual(captions.PROJECTS[2], "Life Mem App")
        self.assertEqual(captions.DETAILS[2], "记下走过的路")
        script = (AUDIO / "双人台词.txt").read_text().splitlines()
        rows = json.loads((EP / "release/layers/strips.json").read_text())
        labels = {r["file"]: r["name"] for r in rows if r["channel"] == 3}
        for i, (_, _, role, text) in enumerate(CUES, 1):
            self.assertEqual(labels[f"line-{i:02}.png"], captions.caption_text(text))
            self.assertIn(("妈妈" if role == "mom" else "小孩哥") + "　" + text, script)
        with TemporaryDirectory() as temp:
            exported = Path(temp) / "walk.srt"
            captions.export_srt(exported)
            self.assertEqual(exported.read_text(), (EP / "video/walk.srt").read_text())


if __name__ == "__main__":
    unittest.main()
