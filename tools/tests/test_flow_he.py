"""Lectiile de cuvinte din ebraica ca parcurs (issue 4): panou pentru fiecare cuvant nou,
exercitii de mai multe feluri cu el, teoria intre exercitii, cuvintele lectiilor trecute revin."""
import glob
import os
import sqlite3
import sys
import unittest

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hebrew_lessons import HebrewCourse  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HE_DB = os.path.join(ROOT, "app", "src", "main", "assets", "content_he.db")


def _mentions(e, k, lem):
    return e.get("lemma") == k or e.get("form") == lem or e.get("ans") == lem \
        or any(p.get("l") == lem for p in e.get("pairs") or [])


class TestHebrewFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = sorted(glob.glob(os.path.join(ROOT, "content", "he", "units", "*.yaml")))
        units_in = [yaml.safe_load(open(f, encoding="utf-8")) for f in files]
        cls.course = HebrewCourse(sqlite3.connect(HE_DB), units_in)
        cls.units, cls.errors, _ = cls.course.compile()
        cls.les = {l["id"]: l for u in cls.units for l in u["lessons"]}

    def lem(self, k):
        return self.course.lex[k][0]

    def test_vocab_lessons_are_flows(self):
        for lid in ("h03l01", "h03l02", "h03l03"):
            self.assertTrue(self.les[lid].get("flow"), lid)
            self.assertEqual(self.les[lid]["rounds"], 1)
        self.assertFalse(self.les["h01l01"].get("flow"))

    def test_words_introduced_then_practiced(self):
        for lid in ("h03l01", "h03l02", "h03l03"):
            ex = self.les[lid]["exercises"]
            for k in self.les[lid]["vocab"]:
                card = [i for i, e in enumerate(ex) if e["k"] == "card" and e.get("lemma") == k]
                self.assertEqual(len(card), 1, (lid, k))
                uses = [i for i, e in enumerate(ex) if e["k"] != "card" and _mentions(e, k, self.lem(k))]
                self.assertGreaterEqual(len(uses), 4, (lid, k))
                self.assertLess(card[0], uses[0], (lid, k))

    def test_theory_is_inside(self):
        l = self.les["h03l01"]
        cards = [e["q"] for e in l["exercises"] if e["k"] == "card" and not e.get("lemma")]
        self.assertEqual(cards, [c["title"] for c in l["theory"]])
        self.assertEqual(l["exercises"][0]["k"], "card")

    def test_old_words_come_back(self):
        old = self.les["h03l01"]["vocab"]
        ex = self.les["h03l02"]["exercises"]
        back = {k for k in old for e in ex if e["k"] != "card" and _mentions(e, k, self.lem(k))}
        self.assertGreaterEqual(len(back), 3)

    def test_unit_test_has_no_cards(self):
        self.assertFalse([e for e in self.les["h03_test"]["exercises"] if e["k"] == "card"])

    def test_build_is_clean(self):
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
