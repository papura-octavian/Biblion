# Ebraica, partea 1: fundația cu două limbi — plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** aplicația învață două limbi. Alegi greaca sau ebraica la prima pornire și schimbi limba din titlu. În ebraică, deocamdată, poți citi tot VT, cu foaia fiecărui cuvânt și versetul zilei.

**Architecture:** două conținuturi separate:
- greaca: `content.db` și `assets/audio`, neschimbate;
- ebraica: `content_he.db` și `assets/audio_he`, construite de `tools/build_hebrew.py` din `content/he/`.

Aplicația ține câte un `Repository` și un `AudioPlayer` pentru fiecare limbă. Navigarea se recreează la schimbarea limbii. Progresul stă în aceeași `UserDb`, separat prin id-uri (lecții `h…`, cuvinte `H…`).

**Tech Stack:** Kotlin, Jetpack Compose, Room, DataStore, ExoPlayer; Python 3 (venv în `tools/.venv`), SQLite, PyYAML; datele din Verset-Finder (WLC, OSHB, STEPBible).

**Spec:** `docs/superpowers/specs/2026-12-05-ebraica-design.md`

**Planurile următoare** (se scriu după ce partea 1 e gata și testată):
- Partea 2: alfabetul ebraic, vocea și tastatura.
- Partea 3: cântările și release-ul v2.0.0.

Partea 1 **nu se publică singură**: se lucrează pe ramura `ebraica`, fără push pe `main`, pentru că fiecare push pe `main` face un release.

## Global Constraints

- Româna din aplicație, din conținut și din subiectele commit-urilor: cu diacritice (ș ț ă î â, cu virgulă).
- Comentariile din cod: în română, fără diacritice, ca în restul codului.
- Permisiunea INTERNET doar pentru actualizări; nicio altă folosire a rețelei.
- Greaca nu se schimbă:
  - `tools/build_content.py` produce același `content.db` (se verifică prin `md5sum tools/out/audio_list.json` și numărul de exerciții din `tools/out/report.md`, înainte și după);
  - nicio lecție greacă nu-și schimbă id-ul.
- Stilul: alb/negru, fără culori de accent, fără emoji, fără texte de umplutură; Setările rămân scurte.
- Fără gamificare.
- Codurile limbilor: `grc` (greacă), `he` (ebraică).
- Titlurile din aplicație: `Βιβλίον` și `סֵפֶר`.
- Fontul ebraic: Ezra SIL (SIL OFL 1.1), fișierul `app/src/main/res/font/ezra_sil.ttf`. Descărcarea lui de pe software.sil.org cere acordul autorului.
- Atribuiri ebraice, afișate în foaia cuvântului: `Text: WLC (domeniu public) · Morfologie: OSHB (CC BY 4.0) · Lexicon: STEPBible (CC BY 4.0)`.
- Commit-uri doar pe ramura `ebraica`, cu acordul autorului. Fiecare commit se încheie cu `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **Instalări vechi** (au `level` setat, nu au `language`): pornesc direct în greacă, cu tot progresul, fără ecranul de alegere. Test: `startRoute` în Task 4.
2. **Cuvinte legate cu maqaf** (אֶת־יְהוָה): fiecare parte se poate apăsa separat și deschide lema ei. Teste: `split_words` în Task 1 și alinierea `words` în Task 3.
3. **Recapitularea și greșelile nu amestecă limbile:** în ebraică nu apar cartonașe G… și invers. Test: `ofLanguage` în Task 4.
4. **Schimbarea limbii în timp ce ești într-o lecție sau în Citire:** după schimbare, ecranele deschise aparțin limbii noi; nu rămâne un ViewModel cu conținutul vechi. Verificat manual în Task 6.
5. **Mărimea textului din Setări** se aplică și textului ebraic, fără să taie vocalele de sus și de jos (line height). Verificat manual în Task 7.

---

### Task 1: `tools/hebrew.py` — unelte pentru textul ebraic

**Files:**
- Create: `tools/hebrew.py`
- Test: `tools/tests/test_hebrew.py`

**Interfaces:**
- Produces:
  - `nfc(s: str) -> str`
  - `strip_points(s: str) -> str`: scoate niqqud, dagheș, meteg și punctele ש/שׂ; păstrează literele, inclusiv formele finale.
  - `split_words(text: str) -> list[str]`: împarte la spații și la maqaf `־`; scoate sof pasuq `׃` și paseq `׀`; ignoră bucățile fără literă.
  - `split_prefixes(word: str, prefixes: str) -> list[str]`: `prefixes` sunt codurile OSHB în ordine (de exemplu `"cb"`). Fiecare cod consumă exact o consoană cu semnele ei. Întoarce părțile, iar ultima e restul cuvântului.
  - `PREFIX_RO: dict[str, str]`:
    - `c`: „și”;
    - `b`: „în, cu”;
    - `l`: „la, pentru”;
    - `k`: „ca, precum”;
    - `m`: „din, de la”;
    - `d`: „articolul (cel, cea)”;
    - `i`: „oare? (întrebare)”;
    - `s`: „care”.

- [ ] **Step 1: Write the failing test** (`unittest`, fără dependențe noi)

```python
class TestHebrew(unittest.TestCase):
    def test_split_words_gen_1_1(self):
        self.assertEqual(len(split_words("בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ׃")), 7)
    def test_split_words_maqaf(self):
        w = split_words("הַלְלוּ אֶת־יְהוָה כָּל־גּוֹיִם שַׁבְּחוּהוּ כָּל־הָאֻמִּים׃")
        self.assertEqual(len(w), 8)
        self.assertEqual(w[1], "אֶת")
        self.assertEqual(w[-1], "הָאֻמִּים")
    def test_strip_points(self):
        self.assertEqual(strip_points("בְּרֵאשִׁית"), "בראשית")
    def test_split_prefixes(self):
        self.assertEqual(split_prefixes("בְּרֵאשִׁית", "b"), ["בְּ", "רֵאשִׁית"])
        self.assertEqual(split_prefixes("הַשָּׁמַיִם", "d"), ["הַ", "שָּׁמַיִם"])
        self.assertEqual(split_prefixes("וּבַיּוֹם", "cb"), ["וּ", "בַ", "יּוֹם"])
        self.assertEqual(split_prefixes("אֱלֹהִים", ""), ["אֱלֹהִים"])
```

- [ ] **Step 2: Run it and check it fails**

Run: `cd tools && .venv/Scripts/python -m unittest tests.test_hebrew -v`

Expected: FAIL (ImportError).

- [ ] **Step 3: Implement the functions in `tools/hebrew.py`.** Semnele sunt caracterele cu `unicodedata.category == "Mn"` din blocul `֑-ׇ`.
- [ ] **Step 4: Run the test again.** Expected: PASS.
- [ ] **Step 5: Commit:** `git add tools/hebrew.py tools/tests/test_hebrew.py`. Mesaj: „Unelte pentru textul ebraic”.

### Task 2: `tools/hebrew_morph.py` — codurile OSHB în română

**Files:**
- Create: `tools/hebrew_morph.py`
- Test: `tools/tests/test_hebrew_morph.py`

**Interfaces:**
- Produces: `describe(code: str) -> str`.
  - Primul caracter e limba: `H` ebraică, `A` aramaică. La aramaică se adaugă la sfârșit „(aramaică)”.
  - Părțile despărțite de `/` se unesc cu „ + ”.
  - Referința e lista oficială OSHB: https://hb.openscriptures.org/parsing/HebrewMorphologyCodes.html. Toate temele verbale de acolo trebuie acoperite.
  - Termenii în română:
    - părți de vorbire: substantiv comun / nume propriu / gentilic; verb; adjectiv; numeral cardinal / ordinal; pronume personal / demonstrativ / interogativ / relativ / nehotărât; prepoziție; conjuncție; adverb; articol; marca complementului direct; negație; interjecție; particulă interogativă / demonstrativă / relativă;
    - sufixe: sufix pronominal / he direcțional / he paragogic / nun paragogic;
    - aspecte și moduri: perfect; perfect consecutiv; imperfect; imperfect consecutiv; coortativ; jusiv; imperativ; participiu activ / pasiv; infinitiv absolut / construit;
    - stări: starea absolută / construită / determinată;
    - genuri: masculin / feminin / comun;
    - numere: singular / plural / dual;
    - persoane: persoana 1 / a 2-a / a 3-a;
    - teme verbale cu numele lor transliterate: Qal, Nifal, Piel, Pual, Hifil, Hofal, Hitpael, Polel, Polal, Hitpolel, Poel, Poal, Palel, Pulal, Qal pasiv, Pilpel, Polpal, Hitpalpel, Nitpael, Pealal, Pilel, Hotpaal, Tifil, Hiștafel, Nitpalel, Nitpoel, Hitpoel; la aramaică: Peal, Peil, Hafel, Afel, Șafel, Itpeel etc.
- Produces: `taught(code: str) -> bool`, care întoarce `False` deocamdată (aceeași semnătură ca `morph.taught`).

- [ ] **Step 1: Write the failing test**

```python
def test_codes(self):
    self.assertEqual(describe("HVqp3ms"), "verb Qal, perfect, persoana a 3-a, masculin, singular")
    self.assertEqual(describe("HR/Ncfsa"), "prepoziție + substantiv comun, feminin, singular, starea absolută")
    self.assertEqual(describe("HTd/Ncmpa"), "articol + substantiv comun, masculin, plural, starea absolută")
    self.assertEqual(describe("HNp"), "nume propriu")
    self.assertEqual(describe("HVpv2mp/Sp3ms"), "verb Piel, imperativ, persoana a 2-a, masculin, plural + sufix pronominal, persoana a 3-a, masculin, singular")
    self.assertEqual(describe("HC/Vqw3ms"), "conjuncție + verb Qal, imperfect consecutiv, persoana a 3-a, masculin, singular")
def test_all_codes_in_data_have_text(self):
    # fiecare cod din original-words.json (prefix H sau A) da un text nevid, fara „?”
    ...
```

- [ ] **Step 2: Run it:** `.venv/Scripts/python -m unittest tests.test_hebrew_morph -v`. Expected: FAIL.
- [ ] **Step 3: Implement `describe` and `taught`.** Codurile necunoscute ridică `ValueError(code)`, ca testul cu toate codurile să le prindă.
- [ ] **Step 4: Run the test again.** Expected: PASS, inclusiv pentru toate codurile din date.
- [ ] **Step 5: Commit.** Mesaj: „Analiza gramaticală ebraică în română”.

### Task 3: `tools/build_hebrew.py` — `content_he.db`

**Files:**
- Create: `tools/content_schema.py`, care conține `SCHEMA` (mutat din `build_content.py`, neschimbat) și `create(db)`.
- Modify: `tools/build_content.py`: folosește `content_schema.create(db)` și nimic altceva.
- Modify: `tools/vfdata.py`:
  - adaugă `OT_BOOKS`, cu cele 39 de prescurtări din Verset-Finder (`gn` … `ml`);
  - adaugă `Data.hebrew_words(book, ch, v) -> list[tuple[str, str, str]]`, care întoarce (prefixe, lemă `H…`, morfologie) pentru fiecare cuvânt OSHB din verset, decodând `b/H7225|HR/Ncfsa` în `("b", "H7225", "HR/Ncfsa")`.
- Create: `tools/build_hebrew.py`
- Create:
  - `content/he/daily-verses.yaml`: 60 de versete VT bine cunoscute; lista se arată autorului;
  - `content/he/glosses.yaml`: gol la început, același format ca `content/glosses.yaml`.
- Test: `tools/tests/test_build_hebrew.py`

**Interfaces:**
- Consumes: `hebrew.split_words`, `hebrew.strip_points` (Task 1); `hebrew_morph.describe` (Task 2).
- Produces: `app/src/main/assets/content_he.db`, cu aceeași schemă și cu `meta.language = "he"`.
  - `book`: id 1–39, `abbrev` și `name` din Verset-Finder (Geneza … Maleahi).
  - `verse.gr`: textul WLC. `verse.ro`: Cornilescu (rccv), cu sedila corectată ca în `vfdata`.
  - `verse.words`: câte un element pentru fiecare cuvânt din `split_words(gr)`, în aceeași ordine, de forma `lemă|morfologie|prefixe` (de exemplu `H7225|HR/Ncfsa|b`).
    - Construirea **eșuează** dacă numărul de cuvinte din `split_words` diferă de numărul de intrări OSHB ale versetului. Raportul listează versetele cu probleme; zero e ținta, iar orice excepție se notează în raport.
  - `lemma`:
    - `key` `H…`, `lemma` cu vocale, `pron` (transliterarea din lexicon, cu punctele scoase), `gloss` (română), `expl`;
    - `freq` = numărul de apariții în VT;
    - `pos` = prima literă din codul morfologic.
    - `dict` = lema. `audio` NULL în partea 1.
  - `morph`: fiecare cod OSHB folosit, cu `describe(code)`.
  - `daily`: din `content/he/daily-verses.yaml`.
  - `unit`, `lesson`, `vocab`: goale în partea 1.
- Scrie raportul `tools/out/report_he.md`: numărul de cărți, versete și leme, cuvintele fără sens în română și nepotrivirile.

- [ ] **Step 1: Write the failing test.** Construiește baza într-un fișier temporar și verifică:

```python
def test_db(self):
    db = build(out=tmp)  # build(out: str) -> sqlite3.Connection
    self.assertEqual(db.execute("SELECT COUNT(*) FROM book").fetchone()[0], 39)
    gr, words = db.execute("SELECT gr, words FROM verse WHERE book=1 AND chapter=1 AND verse=1").fetchone()
    self.assertEqual(words.split()[0], "H7225|HR/Ncfsa|b")
    gr, words = db.execute("SELECT gr, words FROM verse WHERE book=19 AND chapter=117 AND verse=1").fetchone()
    self.assertEqual(len(words.split()), 8)
    self.assertEqual(words.split()[2].split("|")[0], "H3068")
    self.assertEqual(db.execute("SELECT value FROM meta WHERE key='language'").fetchone()[0], "he")
```

- [ ] **Step 2: Run it.** Expected: FAIL.
- [ ] **Step 3: Implement `build(out)` and `main()` in `tools/build_hebrew.py`.** Ca în `build_content.py`:
  - la sfârșit se tipărește „OK: validarea a trecut.” sau „N ERORI:” cu lista;
  - fișierul se scrie în `app/src/main/assets/content_he.db`;
  - seed-ul de hash se fixează la fel.
- [ ] **Step 4: Run the test again, then the Greek build.** Expected:
  - test PASS;
  - `build_content.py`: „OK: validarea a trecut.”;
  - `md5sum tools/out/audio_list.json` neschimbat față de dinainte de task.
- [ ] **Step 5: Commit.** Include `content_he.db`. Mesaj: „Conținutul ebraic: VT, leme și analiză”.

### Task 4: Limba în aplicație — setări, conținut și repository pe limbă

**Files:**
- Create: `app/src/main/java/space/skipit/biblion/data/Language.kt`
- Modify:
  - `data/Settings.kt`
  - `data/ContentDb.kt`: constructorul primește `asset: String`, iar fișierul copiat se numește `"$asset-${lastUpdateTime}"`; se șterg doar copiile vechi ale aceluiași asset.
  - `data/Repository.kt`
  - `BiblionApp.kt`
  - `audio/AudioPlayer.kt`: primește `dir: String` (`audio` sau `audio_he`) în loc de calea fixă; sunetele de răspuns din `sfx` rămân comune.
  - `gradle/libs.versions.toml`
  - `app/build.gradle.kts`: adaugă `testImplementation(libs.junit)` (junit 4.13.2).
- Test: `app/src/test/java/space/skipit/biblion/data/LanguageTest.kt`

**Interfaces:**
- Produces:

```kotlin
enum class Language(val code: String, val asset: String, val audioDir: String, val title: String,
                    val keyPrefix: String, val label: String, val testament: String) {
    GRC("grc", "content.db", "audio", "Βιβλίον", "G", "Greaca", "Noul Testament"),
    HE("he", "content_he.db", "audio_he", "סֵפֶר", "H", "Ebraica", "Vechiul Testament");
    companion object { fun fromCode(c: String?): Language? }
}
/** Ruta de start: "language" (nicio limbă și niciun nivel), "level" (limba aleasă, nivelul ei lipsește), "main". */
fun startRoute(s: AppSettings): String
```

- `AppSettings` primește:
  - `language: Language` (valoarea efectivă);
  - `languageChosen: Boolean`;
  - `levelHe: Int = Level.NONE`;
  - `bestQuickListenHe: Int = 0`;
  - `fun levelOf(l: Language): Int`;
  - `fun bestQuickOf(l: Language): Int`.
- Logica pentru limba lipsă: dacă cheia `language` lipsește dar `level != NONE`, `language = GRC` și `languageChosen = true` (instalare veche).
- `SettingsStore` primește:
  - `setLanguage(l: Language)`;
  - `setLevel(l: Language, v: Int)`, care înlocuiește `setLevel(v)` (pentru GRC scrie aceeași cheie `level` ca acum);
  - `setBestQuick(l: Language, v: Int)`.
- `Repository(content, user, settings, val language: Language)`; lecțiile ebraice au id-uri care încep cu `h` (din conținut, nu din cod):
  - `progress`, `cards`, `mistakes`, `dueCards()`, `allCards()` și `recentMistakes()` întorc doar elementele limbii: lecțiile după `lessonId in lessonIds`, cartonașele după `key.startsWith(language.keyPrefix)`;
  - `resetAll()` se redenumește `resetLanguage()` și șterge doar progresul, cartonașele, greșelile și nivelul limbii curente;
  - `applyLevel(level)` scrie nivelul limbii curente.
- Funcție pură, testabilă: `fun <T> List<T>.ofLanguage(l: Language, key: (T) -> String, lessonIds: Set<String>?): List<T>`.
- `BiblionApp`: `fun repository(l: Language): Repository` și `fun audio(l: Language): AudioPlayer`, ambele leneșe, câte o instanță pe limbă. `UserDb` și `SettingsStore` sunt comune.

- [ ] **Step 1: Write the failing tests** (`LanguageTest.kt`)

```kotlin
@Test fun oldInstallGoesToGreekMain() =
    assertEquals("main", startRoute(AppSettings(level = Level.BEGINNER, language = Language.GRC, languageChosen = true)))
@Test fun freshInstallAsksLanguage() =
    assertEquals("language", startRoute(AppSettings(level = Level.NONE, languageChosen = false)))
@Test fun hebrewWithoutLevelAsksLevel() =
    assertEquals("level", startRoute(AppSettings(level = Level.BEGINNER, language = Language.HE, languageChosen = true, levelHe = Level.NONE)))
@Test fun cardsFilteredByLanguage() =
    assertEquals(listOf("H7225"), listOf("G3056", "H7225").ofLanguage(Language.HE, { it }, null))
@Test fun fromCode() { assertEquals(Language.HE, Language.fromCode("he")); assertNull(Language.fromCode("xx")) }
```

- [ ] **Step 2: Run them:** `./gradlew testDebugUnitTest --tests "*LanguageTest*"`. Expected: FAIL (compilare).
- [ ] **Step 3: Implement.** Modifică toate apelurile existente (`setLevel`, `setBestQuick`, `resetAll`, `app.repository`, `app.audio`) ca să compileze; deocamdată MainActivity folosește `Language.GRC`.
- [ ] **Step 4: Check.**
  - `./gradlew testDebugUnitTest` → PASS;
  - `./gradlew installDebug` → aplicația pornește în greacă, cu progresul de pe telefon neschimbat.
- [ ] **Step 5: Commit.** Mesaj: „Aplicația ține progresul separat pe limbă”.

### Task 5: Alegerea limbii la prima pornire

**Files:**
- Create: `ui/onboarding/LanguageScreen.kt`
- Modify:
  - `ui/onboarding/OnboardingScreen.kt`: primește `language: Language`;
  - `MainActivity.kt`.

**Interfaces:**
- Consumes: `startRoute`, `Language`, `SettingsStore.setLanguage` și `setLevel` (Task 4).
- Produces: `@Composable fun LanguageScreen(onChoose: (Language) -> Unit)`.

Textele exacte:
- `LanguageScreen`:
  - titlul „Ce vrei să înveți?”;
  - cardul „Greaca” / „Noul Testament”, cu `Ἐν ἀρχῇ ἦν ὁ λόγος` în Gentium;
  - cardul „Ebraica” / „Vechiul Testament”, cu `בְּרֵאשִׁית בָּרָא אֱלֹהִים` în Ezra SIL, de la dreapta la stânga;
  - jos, mic: „Poți schimba oricând, de pe titlu.”
- `OnboardingScreen` pentru `HE`:
  - deasupra: `סֵפֶר` și „Învață ebraica Vechiului Testament, de la alfabet până la citirea textului original.”;
  - variantele: „Sunt începător” („Încep cu alfabetul ebraic.”) și „Știu deja alfabetul” („Lecțiile despre alfabet sunt marcate ca terminate (le poți reface oricând).”).
- Textele grecești rămân neschimbate.

- [ ] **Step 1: Implement `LanguageScreen`.** Rutele din NavHost devin `"language"`, `"level"` și `"main"`, iar `start = startRoute(s)`.
  - După alegerea limbii: `setLanguage`; apoi `"level"` dacă `s.levelOf(l) == NONE`, altfel `"main"`.
  - Toată navigarea stă sub `key(s.language) { BiblionNav(app.repository(s.language), s, app) }`.
  - ViewModel-urile primesc chei cu limba (de exemplu `"reader_${lang.code}"`).
- [ ] **Step 2: Check on the phone.** Fă un backup din Setări, apoi șterge datele aplicației.
  - Apare „Ce vrei să înveți?”.
  - Alegi Ebraica → nivelul ebraic → Acasă.
  - Reinstalarea peste o instalare veche pornește direct în greacă.
  - La sfârșit, readu progresul din backup.
- [ ] **Step 3: Commit.** Mesaj: „La prima pornire alegi greaca sau ebraica”.

### Task 6: Titlul și foaia „Ce înveți”

**Files:**
- Create: `ui/home/LanguageSheet.kt`
- Modify: `ui/home/Dashboard.kt:133` (titlul) și `MainActivity.kt`.

**Interfaces:**
- Consumes: `Language`, `BiblionApp.repository(l)` (Task 4).
- Produces:
  - `@Composable fun LanguageSheet(current: Language, rows: List<LanguageRow>, onPick: (Language) -> Unit, onDismiss: () -> Unit)`;
  - `data class LanguageRow(val language: Language, val where: String)`.
  - `where` = titlul lecției de continuat și unitatea ei (ca pe cardul „Continuă”), sau „Încă neînceput”.

- [ ] **Step 1: Implement.**
  - Titlul: `language.title`, cu fontul limbii, urmat de `⌄` mic, în culoarea `onSurfaceVariant`. Apăsat, deschide `ModalBottomSheet` cu titlul „Ce înveți”.
  - Rândurile: numele limbii, `where` dedesubt și cuvântul-titlu la dreapta; limba curentă e bifată.
  - Alegerea altei limbi: `setLanguage`; dacă nivelul ei e `NONE` → ruta `"level"`.
  - `where` se calculează pe `Dispatchers.IO`, cu `app.repository(other)`.
- [ ] **Step 2: Check on the phone.**
  - Treci greacă → ebraică → greacă de pe titlu; progresul grecesc rămâne neatins.
  - Deschide Citire în greacă, schimbă limba: Citire arată VT (Review Focus 4).
- [ ] **Step 3: Commit.** Mesaj: „Schimbi limba apăsând titlul”.

### Task 7: Textul ebraic pe ecran

**Files:**
- Create:
  - `app/src/main/res/font/ezra_sil.ttf`, plus licența în `app/src/main/assets/licenses/` (unde stau celelalte licențe);
  - `ui/common/ScriptText.kt`.
- Modify: `ui/theme/Theme.kt` (`val EzraSil = FontFamily(Font(R.font.ezra_sil))`).

**Interfaces:**
- Produces:
  - `@Composable fun ScriptText(text: String, language: Language, size: Int, modifier: Modifier = Modifier, color: Color = Color.Unspecified)`;
  - pentru `HE`: font Ezra SIL, `TextDirection.Rtl`, `TextAlign.Start` (care în RTL înseamnă dreapta), `lineHeight = size * 1.5`, mărime prin `gsp(size)`;
  - pentru `GRC`: exact ce face acum `Text(fontFamily = Gentium, fontSize = gsp(size))`;
  - `fun fontOf(l: Language): FontFamily`.

- [ ] **Step 1: Implement.** Descărcarea fontului cere acordul autorului, cerut la aprobarea planului.
- [ ] **Step 2: Check visually.** Temporar, cu un `@Preview` sau un ecran de probă, arată Geneza 1:1 și Psalmul 117:1 la mărimea minimă și maximă a textului. Vocalele de sus și de jos nu se taie. `@Preview`-ul se șterge înainte de commit.
- [ ] **Step 3: Commit.** Mesaj: „Fontul ebraic și textul de la dreapta la stânga”.

### Task 8: Citire VT și foaia cuvântului ebraic

**Files:**
- Modify:
  - `data/Models.kt`: `WordRef` primește `prefixes: String = ""`;
  - `data/ContentDb.kt`: `chapter()` citește al treilea câmp din `words`;
  - `ui/reader/ReaderScreen.kt`.

**Interfaces:**
- Consumes: `ScriptText`, `fontOf` (Task 7); `Repository.language` (Task 4).
- Produces: `WordDetail` primește `parts: List<Pair<String, String>>` (bucata de text și sensul ei). E gol la greacă; la ebraică vine din `split_prefixes`, refăcut în Kotlin ca `Hebrew.splitPrefixes(word, prefixes)` în `hebrew/Hebrew.kt`, cu aceleași cazuri de test ca în Task 1, puse în `HebrewTest.kt`. `PREFIX_RO` are aceleași texte.

- [ ] **Step 1: Write the failing test** `HebrewTest.kt`: aceleași patru cazuri `split_prefixes` din Task 1 și `splitWords` pe Psalmul 117:1 → 8.
- [ ] **Step 2: Run it:** `./gradlew testDebugUnitTest --tests "*HebrewTest*"`. Expected: FAIL.
- [ ] **Step 3: Implement `Hebrew.kt`, then the reader.**
  - `VerseView` afișează versetul cu `ScriptText`; în ebraică, fiecare cuvânt din `Hebrew.splitWords` (pe maqaf și spații) se poate apăsa. Maqaf-ul rămâne vizibil între bucăți.
  - `WordSheet` pentru ebraică:
    - cuvântul mare;
    - părțile, ca rânduri „בְּ — în, cu”;
    - lema, cum se citește și „apare de N ori în VT”;
    - sensul;
    - analiza (`morph.ro`);
    - explicația, dacă există;
    - rândul de atribuiri din Global Constraints.
  - Codul Nestle1904 nu apare în ebraică.
  - Lista de cărți arată cele 39 de cărți VT.
- [ ] **Step 4: Check.** `./gradlew testDebugUnitTest` → PASS. Pe telefon:
  - Geneza 1:1: apeși בְּרֵאשִׁית → „בְּ — în, cu” și „רֵאשִׁית — început; cel dintâi”;
  - Psalmul 117:1: apeși יְהוָה (după maqaf) → lema H3068;
  - Daniel 2:4 (aramaică): analiza se termină cu „(aramaică)”.
- [ ] **Step 5: Commit.** Mesaj: „Citire: Vechiul Testament în ebraică, cu foaia fiecărui cuvânt”.

### Task 9: Acasă, Învață, Gramatică și jocurile în ebraică

**Files:**
- Modify:
  - `ui/home/Dashboard.kt`: versetul zilei cu `ScriptText`;
  - `ui/home/HomeScreen.kt`;
  - `ui/grammar/GrammarScreen.kt`;
  - `ui/games/Games.kt`: textul „Încă nu ai destule cuvinte”, cu varianta pe limbă;
  - `ui/review/ReviewScreen.kt`.

- [ ] **Step 1: Implement.**
  - Fiecare ecran folosește repository-ul limbii curente (vine deja prin `key(language)` din Task 5) și `ScriptText` pentru textul original.
  - Cât timp cursul ebraic e gol, Învață și Gramatică arată doar un rând gri, scurt: „Lecțiile de ebraică vin în versiunea următoare.” Rândul există doar pe ramura `ebraica` și se șterge în partea 2.
  - Exersează arată același mesaj de „nu ai destule cuvinte” ca la greacă, adaptat: „Cuvintele apar aici după primele lecții.”
- [ ] **Step 2: Check on the phone.** În ebraică:
  - Acasă arată versetul zilei în ebraică, aliniat la dreapta, cu Cornilescu dedesubt;
  - nicio parte din ecrane nu arată conținut grecesc.
- [ ] **Step 3: Commit.** Mesaj: „Acasă și restul ecranelor urmează limba aleasă”.

### Task 10: Licențe și testul autorului

**Files:**
- Modify: ecranul Despre/Licențe. Se găsește cu `grep -rn "CC BY-NC" app/src/main`.

- [ ] **Step 1: Add the licences.** WLC (domeniu public), OSHB (CC BY 4.0), STEPBible TBESH (CC BY 4.0), Ezra SIL (SIL OFL 1.1).
- [ ] **Step 2: Build everything.**
  - `build_content.py` → „OK: validarea a trecut.” și același md5 al listei audio;
  - `build_hebrew.py` → „OK: validarea a trecut.”;
  - `./gradlew testDebugUnitTest installDebug` → PASS și instalare.
- [ ] **Step 3: Hand over a short test list to the author.** Autorul testează singur, pe baza listei:
  - prima pornire;
  - schimbarea limbii din titlu;
  - Citire VT și foaia cuvântului;
  - versetul zilei;
  - greaca neschimbată.
- [ ] **Step 4: Commit.** Mesaj: „Licențele pentru textul și fontul ebraic”.
