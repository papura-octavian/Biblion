import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hebrew import split_words, strip_points, split_prefixes, PREFIX_RO, ro_translit, clean_lemma  # noqa: E402


class TestHebrew(unittest.TestCase):
    def test_split_words_gen_1_1(self):
        self.assertEqual(len(split_words("בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ׃")), 7)

    def test_split_words_maqaf(self):
        w = split_words("הַלְלוּ אֶת־יְהוָה כָּל־גּוֹיִם שַׁבְּחוּהוּ כָּל־הָאֻמִּים׃")
        self.assertEqual(len(w), 8)
        self.assertEqual(w[1], "אֶת")
        self.assertEqual(w[-1], "הָאֻמִּים")

    def test_split_words_paseq(self):
        self.assertEqual(len(split_words("כִּי גָבַר עָלֵינוּ ׀ חַסְדּוֹ")), 4)

    def test_strip_points(self):
        self.assertEqual(strip_points("בְּרֵאשִׁית"), "בראשית")

    def test_split_prefixes(self):
        self.assertEqual(split_prefixes("בְּרֵאשִׁית", "b"), ["בְּ", "רֵאשִׁית"])
        self.assertEqual(split_prefixes("הַשָּׁמַיִם", "d"), ["הַ", "שָּׁמַיִם"])
        self.assertEqual(split_prefixes("וּבַיּוֹם", "cb"), ["וּ", "בַ", "יּוֹם"])
        self.assertEqual(split_prefixes("אֱלֹהִים", ""), ["אֱלֹהִים"])

    def test_ro_translit(self):
        self.assertEqual(ro_translit("sha.ma.yim"), "șamaim")
        self.assertEqual(ro_translit("ye.ru.sha.laim"), "ierușalaim")
        self.assertEqual(ro_translit("che.sed"), "hesed")
        self.assertEqual(ro_translit("e.rets"), "ereț")

    def test_clean_lemma(self):
        self.assertEqual(clean_lemma("יְרוּשָׁלִַ֫ם, יְרוּשְׁלֵם"), "יְרוּשָׁלִַם")
        self.assertEqual(clean_lemma("אֶ֫רֶץ"), "אֶרֶץ")

    def test_prefix_meanings(self):
        self.assertEqual(set(PREFIX_RO), set("cblkmdis"))


class TestPronounce(unittest.TestCase):
    def test_pronounce_genesis(self):
        from hebrew import pronounce
        self.assertEqual(pronounce("בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ׃"),
                         "bereșit bara elohim et hașamaim veet haareț")

    def test_pronounce_rules(self):
        from hebrew import pronounce_word
        cases = {
            "וּבַיּוֹם": "uvaiom", "רוּחַ": "ruah", "כָּל־": "kol", "חָכְמָה": "hohma", "הִנְנִי": "hineni",
            "מִשְׁפָּט": "mișpat", "יִשְׂרָאֵל": "israel", "דָּבָר": "davar", "מֶלֶךְ": "meleh", "שָׁלוֹם": "șalom",
            "תּוֹרָה": "tora", "יְהוָה": "Adonai", "אֲדֹנָי": "adonai", "יָד": "iad",
            # reguli in plus: g inainte de e/i, yod dupa țere, yod mut inainte de vav final, vav dublat
            "גִּבּוֹר": "ghibor", "אֱלֹהֵי": "elohei", "עָלָיו": "alav", "צִוָּה": "țiva", "יִשְׁתַּחֲווּ": "iștahavu",
            "הַלְלוּ": "halelu", "וַיְהִי": "vaihi", "לֹא": "lo", "מִזְבֵּחַ": "mizbeah", "יְרוּשָׁלִַם": "ierușalaim",
            "לַיהוָה": "ladonai", "שְׁמַע": "șema", "יִשְׁמְרוּ": "ișmeru", "בִּנְאוֹת": "binot", "רְאוּבֵן": "reuven",
        }
        for w, p in cases.items():
            self.assertEqual(pronounce_word(w), p, w)

    def test_pronounce_maqaf(self):
        from hebrew import pronounce
        self.assertEqual(pronounce("כָּל־גּוֹיִם"), "kol goim")

    def test_pron_breakdown(self):
        from hebrew import pron_breakdown
        self.assertEqual(pron_breakdown("בְּרֵאשִׁית"), "בְּ = be, רֵא = re, שִׁי = și, ת = t")
        self.assertEqual(pron_breakdown("שָׁלוֹם"), "שָׁ = șa, לוֹ = lo, ם = m")


class TestQamatsBeforeSilentShva(unittest.TestCase):
    def test_stressed_qamats_reads_a(self):
        # WLC are meteg/accent pe qamats (הָֽיְתָה, לָ֑יְלָה), dar clean() le scoate: se citesc „a”
        from hebrew import pronounce_word
        self.assertEqual(pronounce_word("הָיְתָה"), "haita")
        self.assertEqual(pronounce_word("לָיְלָה"), "laila")

    def test_qamats_qatan_unchanged(self):
        from hebrew import pronounce_word
        self.assertEqual(pronounce_word("חָכְמָה"), "hohma")


class TestReviewFixes(unittest.TestCase):
    # gasite la revizia finala: silaba singura cu șva, iod urmat de șuruq, șva final inaintea unui א mut
    def test_lone_letter_shva_is_vocal(self):
        from hebrew import pronounce_word
        self.assertEqual(pronounce_word("בְּ"), "be")
        self.assertEqual(pronounce_word("מְ"), "me")

    def test_yod_before_shuruq(self):
        from hebrew import pronounce_word, graphemes
        self.assertEqual(pronounce_word("הָיוּ"), "haiu")
        self.assertIn("וּ", graphemes("הָיוּ"))

    def test_shva_before_mute_alef_is_final(self):
        from hebrew import pronounce_word
        self.assertEqual(pronounce_word("שָׁוְא"), "șav")


class TestLetters(unittest.TestCase):
    def test_letters_table(self):
        from hebrew import LETTERS, LETTER_AUDIO, LETTER_SPOKEN
        self.assertEqual(len({strip_points(l[0]) for l in LETTERS}), 22)
        self.assertEqual(len({l[1] for l in LETTERS if l[1]}), 5)
        for l in LETTERS:
            self.assertTrue(LETTER_AUDIO[l[0]].startswith("letter_"), l)
            self.assertIn(l[0], LETTER_SPOKEN)
            if l[1]:
                self.assertEqual(LETTER_AUDIO[l[1]], LETTER_AUDIO[l[0]])
        self.assertEqual(LETTER_AUDIO["בּ"], "letter_bet.ogg")
        self.assertEqual(len(set(LETTER_AUDIO.values())), len(LETTERS))

    def test_vowels_table(self):
        from hebrew import VOWELS
        self.assertEqual(len(VOWELS), 12)
        self.assertEqual(dict((v[0], v[2]) for v in VOWELS)["ָ"], "a")

    def test_graphemes(self):
        from hebrew import graphemes, QAMATS_O, FURTIVE, DAGESH
        self.assertEqual(graphemes("בָּא"), {"בּ", "ָ", "א"})
        self.assertEqual(graphemes("מֶלֶךְ"), {"מ", "ֶ", "ל", "ך", "ְ"})
        self.assertIn(QAMATS_O, graphemes("חָכְמָה"))
        self.assertIn(FURTIVE, graphemes("רוּחַ"))
        self.assertIn("וּ", graphemes("רוּחַ"))
        self.assertIn("וֹ", graphemes("שָׁלוֹם"))
        self.assertIn(DAGESH, graphemes("הַשָּׁמַיִם"))
        self.assertNotIn(DAGESH, graphemes("בָּא"))
        self.assertIn("שׂ", graphemes("יִשְׂרָאֵל"))


def _frequent_words(n=200):
    import sqlite3
    db = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                      "app", "src", "main", "assets", "content_he.db")
    rows = sqlite3.connect(db).execute("SELECT lemma FROM lemma WHERE key NOT LIKE 'Hp-%' ORDER BY freq DESC")
    out = [r[0] for r in rows if " " not in r[0] and "־" not in r[0]]
    return out[:n]


def _sound_signs(w):
    # fara meteg, maqaf si accente: ce ramane trebuie sa difere
    return "".join(ch for ch in w if ch not in "ֽ־" and not ("֑" <= ch <= "֯"))


class TestTraps(unittest.TestCase):
    def test_audible_traps_sound_different(self):
        import random
        from hebrew import spelling_traps, pronounce_word
        for i, w in enumerate(_frequent_words()):
            traps = spelling_traps(w, random.Random(i), True, 3)
            self.assertEqual(len(set(traps)), len(traps), w)
            for t in traps:
                self.assertNotEqual(pronounce_word(t), pronounce_word(w), (w, t))

    def test_traps_differ_by_letters(self):
        import random
        from hebrew import spelling_traps
        words = _frequent_words()
        found = 0
        for i, w in enumerate(words):
            for t in spelling_traps(w, random.Random(i), False, 3):
                found += 1
                self.assertNotEqual(_sound_signs(t), _sound_signs(w), (w, t))
                self.assertEqual(len(strip_points(t)), len(strip_points(w)), (w, t))
        self.assertGreater(found, 2 * len(words))

    def test_pron_traps(self):
        import random
        from hebrew import pron_traps
        traps = pron_traps("שָׁלוֹם", random.Random(1), 3)
        self.assertEqual(len(set(traps)), 3)
        self.assertNotIn("șalom", traps)
        for t in traps:
            self.assertEqual(len(t), len("șalom"))


class TestStress(unittest.TestCase):
    # accentul pentru voce: semnul U+05AB (ole, ca in lexicon) pe litera silabei accentuate, cand nu e ultima
    def test_stress_like(self):
        from hebrew import stress_like
        H = "֫"
        self.assertEqual(stress_like("הָאָרֶץ", "אֶ֫רֶץ"), "הָאָ" + H + "רֶץ")      # lema cu ole, forma cu articol
        self.assertEqual(stress_like("מֶלֶךְ", "מֶ֫לֶךְ"), "מֶ" + H + "לֶךְ")
        self.assertEqual(stress_like("אֲרָצוֹת", "אֶ֫רֶץ"), "אֲרָצוֹת")            # alta terminatie: accentul se muta
        self.assertEqual(stress_like("הַשָּׁמַיִם", "שָׁמַיִם"), "הַשָּׁמַ" + H + "יִם")  # -aim: mereu pe penultima
        self.assertEqual(stress_like("בָּרָא", "בָּרָא"), "בָּרָא")
        self.assertEqual(stress_like("בַּיִת"), "בַּ" + H + "יִת")

    def test_letter_names_stressed(self):
        # numele cu doua silabe se accentueaza pe prima (Alef, nu alEf): vocea are nevoie de semn
        from hebrew import LETTER_SPOKEN
        H = "֫"
        for x in ("א", "ג", "ד", "ז", "ל", "ס", "ע", "צ"):
            self.assertIn(H, LETTER_SPOKEN[x], x)
            self.assertEqual(LETTER_SPOKEN[x].index(H), 2 if x not in "גד" else 3, x)
        for x in ("בּ", "מ", "ת", "שׁ"):
            self.assertNotIn(H, LETTER_SPOKEN[x], x)


if __name__ == "__main__":
    unittest.main()
