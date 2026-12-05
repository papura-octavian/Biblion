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


if __name__ == "__main__":
    unittest.main()
