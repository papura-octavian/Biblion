import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hebrew import strip_points  # noqa: E402
from hebrew_songs import align, load_songs, passage, song_unit  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(os.path.dirname(os.path.dirname(HERE)), "app", "src", "main", "assets", "content_he.db")


class TestSongs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(DB)
        cls.zp = passage(cls.db, "zp 3:14-17")
        cls.ps = passage(cls.db, "ps 117:1-2")

    def test_align_plene_spelling(self):
        # ebraica moderna scrie cu ו/י in plus (אלוהיך pentru אֱלֹהַיִךְ); ה׳ e numele divin
        start = next(n for n, w in enumerate(self.zp) if w["v"] == "zp 3:17")  # dupa randul de dinainte
        got = align("ה׳ אלוהיך בקרבך,", self.zp, start)
        self.assertEqual([strip_points(w["gr"]) for w in got], ["יהוה", "אלהיך", "בקרבך"])
        self.assertEqual({w["v"] for w in got}, {"zp 3:17"})

    def test_align_unknown_word_fails(self):
        with self.assertRaises(ValueError) as e:
            align("שלום ציון", self.zp)
        self.assertIn("שלום", str(e.exception))

    def test_align_maqaf_joined(self):
        # „הללויה” se canta legat: in WLC sunt doua cuvinte, הַלְלוּ־יָהּ (117:2)
        got = align("הללויה!", self.ps)
        self.assertEqual([strip_points(w["gr"]) for w in got], ["הללו", "יה"])
        self.assertEqual([w["v"] for w in got], ["ps 117:2", "ps 117:2"])
        self.assertTrue(got[0]["mq"])

    def test_song_words_keep_verse_position(self):
        # la 3:15 cantarea are אַל־תִּירָאִי din 3:16 (in 3:15 e לֹא־תִירְאִי)
        got = align("אל תיראי!", self.zp)
        self.assertEqual([w["v"] for w in got], ["zp 3:16", "zp 3:16"])
        row = self.db.execute("SELECT words FROM verse v JOIN book b ON b.id=v.book "
                              "WHERE b.abbrev='zp' AND chapter=3 AND verse=16").fetchone()[0].split(" ")
        self.assertTrue(row[got[0]["i"]].startswith("H0408|"))  # אַל

    def test_refrain_written_once(self):
        songs = load_songs(self.db)
        zp = next(s for s in songs if s["id"] == "zp3")
        refr = [s for s in zp["sections"] if s["title"] == "Refren"]
        self.assertGreater(len(refr), 1)
        self.assertTrue(refr[0]["lines"])
        self.assertFalse(refr[0]["short"])
        for s in refr[1:]:
            self.assertTrue(s["short"])
            self.assertEqual(s["lines"], [])
        self.assertEqual(refr[0]["repeat"], 2)

    def test_song_lesson_teaches_song_words(self):
        from build_hebrew import _units, CONTENT
        from hebrew_lessons import HebrewCourse
        songs = load_songs(self.db)
        units = _units(os.path.join(CONTENT, "units")) + [song_unit(songs)]
        units_out, errors, _ = HebrewCourse(self.db, units).compile()
        self.assertEqual(errors, [])
        hs = units_out[-1]
        self.assertEqual([l["id"] for l in hs["lessons"]], ["hs01", "hs02"])
        zp = next(s for s in songs if s["id"] == "zp3")
        sung = {strip_points(w["gr"]) for sec in zp["sections"] for ln in sec["lines"] for w in ln["words"]}
        les = hs["lessons"][1]
        builds = [e for e in les["exercises"] if e["k"] == "listen_build"]
        self.assertTrue(builds)
        for e in builds:
            for t in e["answers"][0]:
                self.assertIn(strip_points(t), sung)


if __name__ == "__main__":
    unittest.main()
