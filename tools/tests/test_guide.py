import json
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from guide import GUIDE_TABLE, check_greek, check_hebrew, load_guide, write_guide  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HE_DB = os.path.join(ROOT, "app", "src", "main", "assets", "content_he.db")


def _yaml(text):
    f = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8")
    f.write(text)
    f.close()
    return f.name


class TestGuide(unittest.TestCase):
    def test_load_keeps_order_and_cards(self):
        g = load_guide(_yaml("- id: a\n  title: Cazurile\n  cards:\n    - title: Ce e un caz\n      body: |\n        text\n"
                             "- id: b\n  title: Articolul\n  cards:\n    - title: T\n      body: x\n"))
        self.assertEqual([a["id"] for a in g], ["a", "b"])
        self.assertEqual(g[0]["cards"], [{"title": "Ce e un caz", "body": "text"}])

    def test_written_to_table(self):
        db = sqlite3.connect(":memory:")
        db.execute(GUIDE_TABLE)
        write_guide(db, [{"id": "a", "title": "Cazurile", "cards": [{"title": "T", "body": "x"}]}])
        row = db.execute("SELECT id, ord, title, json FROM guide").fetchone()
        self.assertEqual(row[:3], ("a", 1, "Cazurile"))
        self.assertEqual(json.loads(row[3])["cards"][0]["title"], "T")

    def test_hebrew_word_not_in_ot_is_reported(self):
        from hebrew_lessons import HebrewCourse
        course = HebrewCourse(sqlite3.connect(HE_DB), [])
        g = [{"id": "h", "title": "T", "allow": [], "cards": [
            {"title": "c", "body": "| דָּבָר | cuvânt |\n| זְקְצְפָט | inventat |\n\nTerminația ◌ִים nu se verifică."}]}]
        errors = check_hebrew(course, g)
        self.assertEqual(len(errors), 1)
        self.assertIn("זְקְצְפָט", errors[0])

    def test_hebrew_allow_list_accepts_paradigm_forms(self):
        from hebrew_lessons import HebrewCourse
        course = HebrewCourse(sqlite3.connect(HE_DB), [])
        g = [{"id": "h", "title": "T", "allow": ["זְקְצְפָט"], "cards": [{"title": "c", "body": "זְקְצְפָט"}]}]
        self.assertEqual(check_hebrew(course, g), [])

    def test_real_hebrew_guide_is_valid(self):
        from hebrew_lessons import HebrewCourse
        course = HebrewCourse(sqlite3.connect(HE_DB), [])
        g = load_guide(os.path.join(ROOT, "content", "he", "grammar.yaml"))
        self.assertGreaterEqual(len(g), 6)
        self.assertEqual(check_hebrew(course, g), [])

    def test_real_greek_guide_is_valid(self):
        from lessons import Course
        from vfdata import Data
        g = load_guide(os.path.join(ROOT, "content", "grammar.yaml"))
        self.assertGreaterEqual(len(g), 6)
        self.assertEqual(check_greek(Course(Data()), g), [])

    def test_greek_word_not_in_nt_is_reported(self):
        from lessons import Course
        from vfdata import Data
        g = [{"id": "g", "title": "T", "allow": [], "cards": [{"title": "c", "body": "λόγος și ξυζλωπτ, terminația -ους"}]}]
        errors = check_greek(Course(Data()), g)
        self.assertEqual(len(errors), 1)
        self.assertIn("ξυζλωπτ", errors[0])


if __name__ == "__main__":
    unittest.main()
