"""Lectiile ca parcurs (issue 4): cuvantul nou se prezinta pe un panou, apoi revine in
exercitii de mai multe feluri; teoria apare intre exercitii; cuvintele vechi revin;
propozitii din doua parti legate cu καί."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _course():
    from lessons import Course
    from vfdata import Data
    return Course(Data()).load()


def _mentions(course, e, k):
    """Exercitiul lucreaza cu cuvantul k (lema, forma, perechi, variante, placute)?"""
    w = course.lemma_text(k)
    if e.get("lemma") == k or e.get("form") == w or e.get("ans") == w or e.get("gr") == w:
        return True
    if any(p.get("l") == w for p in e.get("pairs") or []):
        return True
    opts = e.get("opts") or []
    if isinstance(e.get("ans"), int) and e.get("greekOpts") and e["ans"] < len(opts) and opts[e["ans"]] == w:
        return True
    return False


class TestFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = _course()
        cls.lessons = [(u, l) for u in cls.c.units for l in u["lessons"]]
        cls.flows = [(u, l) for u, l in cls.lessons if l.get("flow")]

    def test_vocab_lessons_are_flows(self):
        les = {l["id"]: l for _, l in self.lessons}
        self.assertTrue(les["c07l5"].get("flow"))
        self.assertEqual(les["c07l5"]["rounds"], 1)
        self.assertGreater(len(self.flows), 40)

    def test_new_word_is_introduced_before_its_exercises(self):
        for _, l in self.flows:
            for k in l["vocab"]:
                cards = [i for i, e in enumerate(l["exercises"]) if e["k"] == "card" and e.get("lemma") == k]
                self.assertEqual(len(cards), 1, (l["id"], k))
                first = next(i for i, e in enumerate(l["exercises"]) if e["k"] != "card" and _mentions(self.c, e, k))
                self.assertLess(cards[0], first, (l["id"], k))

    def test_each_new_word_is_practiced_several_times(self):
        for _, l in self.flows:
            for k in l["vocab"]:
                n = sum(1 for e in l["exercises"] if e["k"] != "card" and _mentions(self.c, e, k))
                self.assertGreaterEqual(n, 4, (l["id"], self.c.lemma_text(k)))

    def test_lessons_are_long(self):
        sizes = [sum(1 for e in l["exercises"] if e["k"] != "card") for _, l in self.flows]
        self.assertGreaterEqual(sorted(sizes)[len(sizes) // 2], 30)

    def test_theory_cards_are_inside_the_flow(self):
        for _, l in self.flows:
            titles = [c["title"] for c in l["theory"] if not c.get("vocab")]
            cards = [e["q"] for e in l["exercises"] if e["k"] == "card" and not e.get("lemma")]
            self.assertEqual(cards, titles, l["id"])
            if titles:
                self.assertEqual(l["exercises"][0]["k"], "card", l["id"])

    def test_old_words_come_back(self):
        earlier = set()
        late = 0
        for _, l in self.lessons:
            if l.get("test"):
                continue
            if l.get("flow") and len(earlier) >= 20:
                late += 1
                old = {k for k in earlier for e in l["exercises"] if e["k"] != "card" and _mentions(self.c, e, k)}
                self.assertGreaterEqual(len(old), 3, l["id"])
            earlier |= set(l["vocab"])
        self.assertGreater(late, 20)

    def test_theory_comes_before_writing(self):
        # „Tastatura grecească” trebuie citita inainte de primul cuvant scris
        for _, l in self.flows:
            ex = l["exercises"]
            theory = [i for i, e in enumerate(ex) if e["k"] == "card" and not e.get("lemma")]
            writing = [i for i, e in enumerate(ex) if e["k"] in ("type", "listen", "ro_gr")]
            if theory and writing:
                self.assertLess(max(theory), min(writing), l["id"])

    def test_compound_sentences(self):
        comp = [e for _, l in self.flows for e in l["exercises"] if e.get("compound")]
        self.assertGreater(len(comp), 20)
        for e in comp:
            self.assertIn("καὶ", e["fb"]["gr"])
            self.assertTrue(", iar " in e["fb"]["mean"] or " și " in e["fb"]["mean"], e["fb"]["mean"])
        self.assertTrue(any(", iar " in e["fb"]["mean"] for e in comp))

    def test_iar_only_between_different_subjects(self):
        sm = self.c.sentence_maker()
        known = {k for k, _ in self.c.vocab_order}
        cands = [c for c in sm.candidates(known) if c["kind"] in ("v1", "v3")]
        v1 = [c for c in cands if c["kind"] == "v1"]
        v3 = [c for c in cands if c["kind"] == "v3"]
        self.assertEqual(sm.joiner(v1[0], v1[1]), " și ")       # „Văd casa și beau apa”
        self.assertEqual(sm.joiner(v1[0], v3[0]), ", iar ")     # „Văd casa, iar omul bea apa”
        same = next(b for b in v3 if b is not v3[0] and sm.subject(b) == sm.subject(v3[0]))
        self.assertEqual(sm.joiner(v3[0], same), " și ")

    def test_compound_accepts_every_word_order(self):
        comp = [e for _, l in self.flows for e in l["exercises"] if e.get("compound") and e["k"] == "sentence"]
        # doua propozitii de cate 3 parti: 6 x 6 = 36 de ordini; cu 4 parti intr-una sunt 144, toate corecte
        self.assertGreater(max(len(e["answers"]) for e in comp), 36)
        for e in comp:
            self.assertLessEqual(len(e["answers"]), 200)

    def test_words_are_written(self):
        # „altădată să scrii”: aproape fiecare lectie cere un cuvant scris din memorie
        typed = [l for _, l in self.flows if any(e["k"] == "type" for e in l["exercises"])]
        self.assertGreaterEqual(len(typed), 0.9 * len(self.flows))

    def test_tests_have_no_cards(self):
        for _, l in self.lessons:
            if l.get("test"):
                self.assertFalse([e for e in l["exercises"] if e["k"] == "card"], l["id"])

    def test_build_is_clean(self):
        self.assertEqual(self.c.errors, [])


if __name__ == "__main__":
    unittest.main()
