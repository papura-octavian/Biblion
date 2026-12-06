import json
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import yaml  # noqa: E402

from hebrew import graphemes  # noqa: E402
from hebrew_lessons import HebrewCourse  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, "fixtures", "he_units")
DB = os.path.join(os.path.dirname(os.path.dirname(HERE)), "app", "src", "main", "assets", "content_he.db")


def _fixture():
    with open(os.path.join(FIXTURES, "hx.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


class TestHebrewLessons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(DB)
        cls.course = HebrewCourse(cls.db, [_fixture()])
        cls.units, cls.errors, cls.warnings = cls.course.compile()
        cls.lessons = {l["id"]: l for u in cls.units for l in u["lessons"]}

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_compiles_fixture(self):
        self.assertEqual(self.errors, [])
        self.assertEqual([l for l in self.lessons], ["hxl01", "hxl02", "hx_test"])
        l1 = self.lessons["hxl01"]
        self.assertEqual((l1["rounds"], l1["perRound"], l1["unit"], l1["ord"]), (3, 12, "hx", 1))
        self.assertTrue(self.lessons["hx_test"]["test"])
        self.assertEqual(self.course.vocab_order, [("H0001", "hxl02")])

    def test_letter_exercise(self):
        ex = [e for e in self.lessons["hxl01"]["exercises"] if e["k"] == "letter" and e["gr"] == "בּ"]
        self.assertTrue(ex)
        e = ex[0]
        self.assertEqual(e["opts"][e["ans"]], "b")
        self.assertEqual(len(set(e["opts"])), len(e["opts"]))
        self.assertEqual(e["fb"]["audio"], "letter_bet.ogg")
        self.assertEqual(self.course.audio["letter_bet.ogg"][1], "בֵּית")

    def test_practice_only_learned(self):
        learned = {"א", "בּ", "ב", "מ", "ם", "ל", "ַ", "ָ"}
        words = [e["gr"] for e in self.lessons["hxl01"]["exercises"] if e["k"] == "read"]
        self.assertTrue(words)
        for e in self.lessons["hxl01"]["exercises"]:
            texts = [e.get("gr") or ""] + (e.get("opts", []) if e.get("greekOpts") else [])
            for t in texts:
                if t:
                    self.assertLessEqual(graphemes(t), learned, (e["k"], t))

    def test_every_exercise_has_answer_and_meaning(self):
        for l in self.lessons.values():
            for e in l["exercises"]:
                if e["t"] == "mc":
                    self.assertEqual(len(set(e["opts"])), len(e["opts"]), e)
                    self.assertLess(e["ans"], len(e["opts"]))
                if e["k"] in ("read", "hear", "gr_ro", "ro_gr", "type", "listen"):
                    self.assertTrue(e["fb"]["mean"] and e["fb"]["pron"], e)

    def test_no_ambiguous_practice_words(self):
        # verbele la perfect au qamaț citit „a” (אָמְרוּ = amru), nu „o”; dagheșul de la inceput vine din maqaf
        forms = {f for f, _ in self.course.candidates()}
        self.assertNotIn("אָמְרוּ", forms)
        # הָיְתָה e citit corect („haita”, vezi _QAMATS_A), deci poate intra la exersare
        from hebrew import pronounce_word
        self.assertEqual(pronounce_word("הָיְתָה"), "haita")
        self.assertIn("חָכְמָה", forms)
        self.assertNotIn("נָּא", forms)

    def test_theory_reading_must_match_exercises(self):
        # tabelul „ebraică | se citește” din teorie trebuie sa spuna aceeasi citire ca exercitiile
        u = _fixture()
        u["lessons"][0]["theory"] = [{"title": "Cuvânt cu cuvânt", "body":
                                      "| ebraică | se citește | înseamnă |\n| בָּרָא | bara | a creat |\n"
                                      "| אֱלֹהִים | elohimm | Dumnezeu |"}]
        _, errors, _ = HebrewCourse(self.db, [u]).compile()
        self.assertEqual(len([e for e in errors if "se citește" in e]), 1, errors)
        self.assertIn("elohimm", [e for e in errors if "se citește" in e][0])

    def test_divine_name_never_misspelled(self):
        # variantele gresite pentru יהוה sunt alte cuvinte, nu numele scris altfel
        from hebrew import strip_points
        u = _fixture()
        u["lessons"].append({"id": "hxl03", "title": "Numele", "letters": ["י", "ה", "ו", "ד", "ר", "שׁ", "ת"],
                             "vowels": ["șva", "holam", "hiriq", "țere", "segol", "yhwh", "dagheș"],
                             "vocab": ["H3068"]})
        units, errors, _ = HebrewCourse(self.db, [u]).compile()
        self.assertEqual(errors, [])
        ex = [e for l in units[0]["lessons"] for e in l["exercises"]
              if e.get("greekOpts") and "יהוה" in strip_points(str(e["opts"][e["ans"]]))]
        self.assertTrue(ex)
        for e in ex:
            for i, o in enumerate(e["opts"]):
                if i != e["ans"]:
                    near = sum(x != y for x, y in zip(strip_points(o), "יהוה")) + abs(len(strip_points(o)) - 4)
                    self.assertGreater(near, 1, (e["k"], o))

    def test_divine_name_typing(self):
        from hebrew import strip_points
        # vocea spune „Adonai” (ca אֲדֹנָי): fara „Ascultă și scrie”; la scris se accepta si forma din text, יְהוָה
        u = _fixture()
        u["typing"] = True
        u["lessons"].append({"id": "hxl03", "title": "Numele", "letters": ["י", "ה", "ו", "ד", "ר", "שׁ", "ת"],
                             "vowels": ["șva", "holam", "hiriq", "țere", "segol", "yhwh", "dagheș"],
                             "vocab": ["H3068"]})
        units, errors, _ = HebrewCourse(self.db, [u]).compile()
        self.assertEqual(errors, [])
        ex = [e for l in units[0]["lessons"] for e in l["exercises"] if e["t"] == "type" and strip_points(e["ans"]) == "יהוה"]
        self.assertEqual([e["k"] for e in ex if e["k"] == "listen"], [])
        typed = [e for e in ex if e["k"] == "type"]
        self.assertTrue(typed)
        self.assertIn("יְהוָה", [typed[0]["ans"]] + typed[0]["alts"])

    def test_voice_text_has_stress(self):
        # vocea primeste accentul (U+05AB): din lexicon pentru leme, din accentele WLC pentru forme
        course = HebrewCourse(self.db, [_fixture()], stress={"H0001": "אָ֫ב"})
        course.compile()
        self.assertEqual(course.audio["lemma_H0001.ogg"], ("אָב", "אָ֫ב"))
        from hebrew_lessons import form_audio
        self.assertEqual(course.audio[form_audio("אָב")], ("אָב", "אָ֫ב"))

    def test_untaught_word_is_error(self):
        u = _fixture()
        u["lessons"][1]["exercises"] = [{"read": "שָׁלוֹם"}]
        _, errors, _ = HebrewCourse(self.db, [u]).compile()
        self.assertTrue(any("שָׁלוֹם" in e for e in errors), errors)

    def test_vocab_without_meaning_is_error(self):
        u = _fixture()
        u["lessons"][1]["vocab"] = ["H9999"]
        _, errors, _ = HebrewCourse(self.db, [u]).compile()
        self.assertTrue(any("H9999" in e for e in errors), errors)


class TestBuildWritesLessons(unittest.TestCase):
    def test_build_writes_lessons(self):
        from build_hebrew import build
        tmp = tempfile.mkdtemp()
        audio_list = os.path.join(tmp, "audio_list_he.json")
        db, errors = build(out=os.path.join(tmp, "he.db"), units_dir=FIXTURES, audio_list=audio_list)
        try:
            self.assertEqual(errors, [])
            rows = db.execute("SELECT id, json FROM lesson ORDER BY gord").fetchall()
            self.assertEqual([r[0] for r in rows], ["hxl01", "hxl02", "hx_test"])
            for _, js in rows:
                self.assertTrue(json.loads(js)["exercises"])
            self.assertEqual(db.execute("SELECT lesson FROM vocab WHERE key='H0001'").fetchone()[0], "hxl02")
            self.assertEqual(db.execute("SELECT pron FROM lemma WHERE key='H3068'").fetchone()[0], "Adonai")
            self.assertEqual(db.execute("SELECT pron FROM lemma WHERE key='H8064'").fetchone()[0], "șamaim")
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='lessons'").fetchone()[0], "3")
            self.assertGreater(db.execute("SELECT COUNT(*) FROM form").fetchone()[0], 0)
            with open(audio_list, encoding="utf-8") as f:
                audio = json.load(f)
            self.assertTrue(all(set(a) == {"file", "text", "tts"} for a in audio))
            self.assertIn("letter_bet.ogg", {a["file"] for a in audio})
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
