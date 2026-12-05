import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hebrew_morph import describe, taught  # noqa: E402
from vfdata import DEFAULT_VF  # noqa: E402


class TestHebrewMorph(unittest.TestCase):
    def test_codes(self):
        self.assertEqual(describe("HVqp3ms"), "verb Qal, perfect, persoana a 3-a, masculin, singular")
        self.assertEqual(describe("HR/Ncfsa"), "prepoziție + substantiv comun, feminin, singular, starea absolută")
        self.assertEqual(describe("HTd/Ncmpa"), "articol + substantiv comun, masculin, plural, starea absolută")
        self.assertEqual(describe("HNp"), "nume propriu")
        self.assertEqual(describe("HVpv2mp/Sp3ms"),
                         "verb Piel, imperativ, persoana a 2-a, masculin, plural + sufix pronominal, persoana a 3-a, masculin, singular")
        self.assertEqual(describe("HC/Vqw3ms"), "conjuncție + verb Qal, imperfect consecutiv, persoana a 3-a, masculin, singular")

    def test_aramaic(self):
        self.assertTrue(describe("ANcmsd").endswith("(aramaică)"))

    def test_unknown_raises(self):
        with self.assertRaises(ValueError):
            describe("HZ")

    def test_taught(self):
        self.assertFalse(taught("HNp"))

    def test_all_codes_in_data_have_text(self):
        vf = os.environ.get("VERSET_FINDER", DEFAULT_VF)
        p = os.path.join(vf, "biblia-cautare", "src", "data", "original-words.json")
        with open(p, encoding="utf-8") as f:
            table = json.load(f)["table"]
        codes = {e.split("|")[1] for e in table if e.split("|")[0].split("/")[-1].startswith("H")}
        bad = []
        for c in sorted(codes):
            try:
                if not describe(c) or "?" in describe(c):
                    bad.append(c)
            except ValueError:
                bad.append(c)
        self.assertEqual(bad, [], f"{len(bad)} coduri fara text, ex. {bad[:10]}")


if __name__ == "__main__":
    unittest.main()
