import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "audio"))
from langs import paths, stale  # noqa: E402


class TestAudioLists(unittest.TestCase):
    def test_hebrew_paths(self):
        p = paths("he")
        self.assertTrue(p["list"].endswith(os.path.join("tools", "out", "audio_list_he.json")))
        self.assertTrue(p["assets"].endswith(os.path.join("assets", "audio_he")))
        self.assertTrue(p["check"].endswith("audio_check_he.json"))

    def test_greek_paths_unchanged(self):
        p = paths("grc")
        self.assertTrue(p["list"].endswith(os.path.join("tools", "out", "audio_list.json")))
        self.assertTrue(p["assets"].endswith(os.path.join("assets", "audio")))
        self.assertTrue(p["check"].endswith("audio_check.json"))
        self.assertTrue(p["manifest"].endswith("audio_manifest.json"))

    def test_languages_do_not_share_files(self):
        he, grc = paths("he"), paths("grc")
        for k in he:
            self.assertNotEqual(he[k], grc[k], k)

    def test_stale_only_in_its_folder(self):
        d = tempfile.mkdtemp()
        for f in ("a.ogg", "b.ogg", "c.txt"):
            open(os.path.join(d, f), "w").close()
        self.assertEqual(stale(d, {"a.ogg"}), [os.path.join(d, "b.ogg")])
        self.assertEqual(stale(os.path.join(d, "lipsa"), set()), [])


if __name__ == "__main__":
    unittest.main()
