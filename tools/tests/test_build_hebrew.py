import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from build_hebrew import build  # noqa: E402


class TestBuildHebrew(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.db, cls.errors = build(out=os.path.join(cls.tmp, "he.db"))

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def q(self, sql):
        return self.db.execute(sql).fetchone()

    def test_books(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM book")[0], 39)
        self.assertEqual(self.q("SELECT abbrev, name FROM book WHERE id=1"), ("gn", "Geneza"))

    def test_gen_1_1(self):
        gr, ro, words = self.q("SELECT gr, ro, words FROM verse WHERE book=1 AND chapter=1 AND verse=1")
        self.assertEqual(words.split()[0], "H7225|HR/Ncfsa|b")
        self.assertTrue(ro.startswith("La început"))

    def test_psalm_117_maqaf(self):
        words = self.q("SELECT words FROM verse WHERE book=19 AND chapter=117 AND verse=1")[0].split()
        self.assertEqual(len(words), 8)
        self.assertEqual(words[2].split("|")[0], "H3068")

    def test_pos_ignores_suffix(self):
        # partea de vorbire vine din cuvant, nu din sufixul pronominal de la capat (אָב „tatăl meu” -> N)
        self.assertEqual(self.q("SELECT pos FROM lemma WHERE key='H0001'")[0], "N")
        self.assertEqual(self.q("SELECT pos FROM lemma WHERE key='H0113'")[0], "N")
        self.assertEqual(self.q("SELECT COUNT(*) FROM lemma WHERE pos='S'")[0], 0)

    def test_lemma(self):
        lemma, pron, gloss, freq = self.q("SELECT lemma, pron, gloss, freq FROM lemma WHERE key='H7225'")
        self.assertEqual(lemma, "רֵאשִׁית")
        self.assertEqual(gloss, "început; cel dintâi")
        self.assertGreater(freq, 40)
        self.assertEqual(self.q("SELECT pron FROM lemma WHERE key='H3068'")[0], "Adonai")

    def test_morph(self):
        self.assertEqual(self.q("SELECT ro FROM morph WHERE code='HNp'")[0], "nume propriu")

    def test_meta_and_daily(self):
        self.assertEqual(self.q("SELECT value FROM meta WHERE key='language'")[0], "he")
        self.assertGreaterEqual(self.q("SELECT COUNT(*) FROM daily")[0], 50)

    def test_no_errors(self):
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
