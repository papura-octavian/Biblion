# Ebraica, partea 2: citirea ebraică (alfabet, vocale, voce, tastatură) — plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** în ebraică, Învață are blocul de citire: alfabetul, vocalele, dagheșul și șva, primele cuvinte și Geneza 1:1. Lecțiile au audio (vocea ebraică), exerciții de citire, ascultare și alegere, și scris cu o tastatură ebraică.

**Architecture:**
- Un compilator de lecții separat pentru ebraică, `tools/hebrew_lessons.py`. Scrie același JSON de lecție pe care îl citește aplicația (`Lesson.fromJson`), cu aceleași tipuri de exerciții. Generatorul grecesc (`lessons.py`) nu se atinge: e legat de respirații, accente și diftongi.
- `tools/hebrew.py` primește pronunția (din vocale, israeliana modernă, cu litere românești), tabelul literelor și capcanele.
- Vocea: Piper ebraic din Phonikud, prin `tools/audio/generate.py --lang he`, în `assets/audio_he`.
- Aplicația: o tastatură ebraică, compararea textului ebraic și fonturile și direcția corecte în ecranele de lecție, după `LocalLanguage`.

**Tech Stack:** Python 3 (`tools/.venv`), PyYAML, SQLite; Piper (ONNX), Phonikud, faster-whisper `medium`; Kotlin, Jetpack Compose.

**Spec:** `docs/superpowers/specs/2026-12-05-ebraica-design.md`. Pronunția e confirmată: israeliana modernă.

**Partea 1** e gata pe ramura `ebraica`. **Partea 3** (cântările și release-ul v2.0.0) vine după. Nimic nu se împinge pe `main`.

## Global Constraints

- Româna din aplicație, din conținut și din subiectele commit-urilor: cu diacritice (ș ț ă î â, cu virgulă). Comentariile din cod: în română, fără diacritice.
- Greaca nu se schimbă:
  - `md5(tools/out/audio_list.json)` = `8927070198b9bb36bd82e3393f4b06c9`;
  - `content.db` iese identic după `build_content.py`;
  - în greacă, ecranele de lecție arată exact ca înainte (Gentium, de la stânga la dreapta).
- Regulile cursului:
  - niciun cuvânt nepredat în exerciții;
  - capcanele diferă doar prin litere (în ebraică, vocalele, dagheșul și punctul lui ש contează ca litere; meteg și maqaf nu);
  - multe repetiții (3 runde în blocul de citire);
  - lecțiile nu sunt blocate;
  - sensul e lângă fiecare cuvânt;
  - sunetele de răspuns sunt aceleași.
- Fără gamificare, fără emoji, fără texte de umplutură; stil alb/negru.
- Internetul: aplicația nu folosește rețeaua în plus. Descărcările de unelte (modelele vocii) se fac doar pe calculator, în `tools/audio/models`, și nu intră în git.
- Vocea ebraică: licență necomercială (checkpoint-urile Phonikud „cc-nc”), ca vocea „joy”. În Licențe se trec fișierul vocii alese, licența, setul de date pe care a fost antrenată și articolul Phonikud (Kolani et al. 2025, arXiv:2506.12311).
- Id-urile lecțiilor ebraice încep cu `h` (ex. `h01l01`); cheile cuvintelor sunt `H…`.
- Commit-uri doar pe ramura `ebraica`. Fiecare commit se încheie cu `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **Litere care sună la fel în ebraica modernă** (ט/ת, כּ/ק, ס/שׂ, א/ע, ח/כ, ב/ו) nu apar niciodată ca variante ale aceleiași întrebări de ascultare: ar fi două răspunsuri corecte. Test: `test_audible_traps_sound_different` (Task 1).
2. **Formele finale:** un cuvânt scris cu litera obișnuită la sfârșit (מ în loc de ם) e acceptat, iar pe ecran se arată forma finală. Test: `HebrewTypingTest` (Task 5).
3. **Exercițiile cu cuvinte nepredate:** nicio lecție nu cere un cuvânt cu o literă sau o vocală încă nepredată, iar nicio variantă de răspuns nu e un cuvânt nepredat. Test: validarea din `test_hebrew_lessons.py` (Task 2) și build-ul curat (Task 3).
4. **Textul amestecat român + ebraic** (tabelele din teorie, „de ce”, rândul de jos al exercițiului) arată ebraica cu Ezra SIL, cu vocalele la locul lor, fără să strice ordinea textului românesc. Test: `ScriptSpansTest` (Task 6) și lista autorului.
5. **Greaca neschimbată:** testul md5 (Task 7) și ecranele grecești ale autorului.

---

### Task 1: Pronunția, literele și capcanele ebraice (`tools/hebrew.py`)

**Files:**
- Modify: `tools/hebrew.py`
- Test: `tools/tests/test_hebrew.py`

**Interfaces:**
- Produces:
  - `pronounce_word(word: str) -> str`: pronunția israeliană modernă, cu litere românești, din vocalele WLC. `יְהוָה` → „Adonai”.
  - `pronounce(text: str) -> str`: același lucru pe un text (cuvintele despărțite cu spațiu; maqaf-ul → spațiu).
  - `pron_breakdown(word: str) -> str`: bucățile, ex. „בְּ = be, רֵא = re, שִׁי = și, ת = t”.
  - `LETTERS: list[tuple]`: `(literă, finală_sau_None, nume_ro, sunet, notă)` pentru cele 22 de litere, cu `בּ/ב`, `כּ/כ`, `פּ/פ`, `שׁ/שׂ` ca intrări separate.
  - `LETTER_AUDIO: dict[str, str]`: literă → `letter_<nume>.ogg`. Textul pentru voce e numele literei în ebraică, cu vocale (ex. `בֵּית`).
  - `VOWELS: list[tuple]`: `(semn, nume_ro, sunet)` pentru patah, qamaț, segol, țere, hiriq, holam, qubuț, șuruq, șva, hataf patah, hataf segol, hataf qamaț.
  - `graphemes(word: str) -> set[str]`: literele (cu dagheș, unde schimbă sunetul) și vocalele dintr-un cuvânt. Folosit la „cuvântul se poate citi cu ce s-a învățat”.
  - `spelling_traps(word: str, rnd, audible: bool, n: int) -> list[str]`: variante greșite care diferă printr-o literă sau o vocală. Folosește perechile din spec: ב/כ/פ, ד/ר, ה/ח/ת, ו/ז/ן, ס/ם, ע/צ, ט/מ și vocalele a/i/u/o. Cu `audible=True` se păstrează doar schimbările care se aud. Ies din calcul ט/ת, כּ/ק, ס/שׂ, א/ע, ח/כ, ב/ו, patah/qamaț și țere/segol.
  - `pron_traps(word: str, rnd, n: int) -> list[str]`: pronunții greșite pentru „Cum se citește?”, schimbând un sunet: b/v, k/h, p/f, ș/s, d/r, a/i/u/o/e.

Regulile de pronunție (spec, „Pronunția ebraică”):
- ח și כ fără dagheș se citesc „h”. ה se citește „h”, dar la final, fără mappiq, nu se aude.
- א și ע nu se aud. ו se citește „v”. וֹ = o, וּ = u, iar וּ la început de cuvânt = „u”.
- צ = ț, שׁ = ș, שׂ = s. בּ = b, ב = v; כּ = k, כ = h; פּ = p, פ = f. ג, ד, ת nu se schimbă cu dagheș.
- Dagheșul tare nu dublează consoana.
- Vocalele:
  - patah și qamaț = a;
  - segol și țere = e;
  - hiriq = i;
  - holam = o;
  - qubuț și șuruq = u;
  - hataf = a / e / o.
- Qamaț = o în două cazuri: înaintea unei consoane cu șva mut și înainte de maqaf (כָּל־ → kol).
- Șva se aude „e”:
  - pe prima literă a cuvântului;
  - sub o consoană cu dagheș tare;
  - la al doilea din două șva la rând;
  - sub prima din două consoane identice.

  În rest e mut, iar la final de cuvânt e mereu mut.
- Patah furtiv: ַ sub ח, ע sau הּ final se citește înaintea consoanei (רוּחַ → ruah).
- Yod:
  - după hiriq: „i” (fără dublare);
  - după țere sau segol: nu se aude;
  - ַי sau ָי la final: „ai”;
  - consoană cu vocală: „i” + vocala (יָד → iad).

  Un „ii” rezultat se reduce la „i”.

- [ ] **Step 1: Write the failing tests** în `tools/tests/test_hebrew.py`:
  - `test_pronounce_genesis`: `pronounce("בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ")` == „bereșit bara elohim et hașamaim veet haareț”.
  - `test_pronounce_rules`, perechi exacte:
    - וּבַיּוֹם → uvaiom;
    - רוּחַ → ruah;
    - כָּל־ → kol;
    - חָכְמָה → hohma;
    - הִנְנִי → hineni;
    - מִשְׁפָּט → mișpat;
    - יִשְׂרָאֵל → israel;
    - דָּבָר → davar;
    - מֶלֶךְ → meleh;
    - שָׁלוֹם → șalom;
    - תּוֹרָה → tora;
    - יְהוָה → Adonai;
    - אֲדֹנָי → adonai;
    - יָד → iad.
  - `test_letters_table`: 22 de litere distincte (fără a număra variantele cu dagheș și ש/שׂ de două ori); 5 forme finale; fiecare literă are fișier audio.
  - `test_audible_traps_sound_different`: pentru 200 de cuvinte frecvente din `content_he.db`, nicio capcană `audible=True` nu are aceeași `pronounce_word` ca răspunsul.
  - `test_traps_differ_by_letters`: fiecare capcană diferă de răspuns, dar nu doar prin meteg sau maqaf.
- [ ] **Step 2: Run:** `cd tools && .venv/Scripts/python -m unittest tests.test_hebrew`. Expected: FAIL (lipsesc funcțiile).
- [ ] **Step 3: Implement** în `tools/hebrew.py`.
- [ ] **Step 4: Run** toată suita Python. Expected: PASS.
- [ ] **Step 5: Commit.** Mesaj: „Ebraica: pronunția din vocale, literele și capcanele”.

### Task 2: Compilatorul de lecții ebraice (`tools/hebrew_lessons.py`)

**Files:**
- Create: `tools/hebrew_lessons.py`
- Modify: `tools/build_hebrew.py`, `.gitignore` (adaugă `app/src/main/assets/content_he.db.tmp`)
- Test: `tools/tests/test_hebrew_lessons.py` (cu o unitate mică de test în `tools/tests/fixtures/he_unit.yaml`)

**Interfaces:**
- Consumes: Task 1; `build()` din `build_hebrew.py`, cu tabelele `lemma`, `verse` și `form`.
- Produces:
  - `HebrewCourse(db_conn, units: list[dict])`, cu `.compile() -> (units_out, errors, warnings)`, `.audio: dict[file, text]` și `.vocab_order`.
  - Formatul unei unități YAML, ca la greacă, în `content/he/units/*.yaml`:
    - pe unitate: `id`, `title`, `subtitle`, `tag`, `base_level`, `typing`, `rounds`, `per_round`;
    - pe lecție: `id`, `title`, `theory` (titlu + body Markdown), `letters` (litere noi, ex. `[בּ, ב, מ]`), `vowels` (semne noi, ex. `["ַ", "ָ"]`), `practice: N`, `vocab: [H…]`, `text: "gn 1:1"`, `exercises` (`mc`, `read`, `hear`, `type`, `listen`, `match`).
  - Exercițiile (aceleași chei JSON ca la greacă):
    - `letter`: „Ce sunet are litera?”, variantele fiind sunete;
    - `audio_letter`: „Ascultă și alege litera”, cu `greekOpts`;
    - `match_audio`;
    - `syllable`: kind `letter`, „Ce sunet are?”, cu literă + vocală (בָּ), variantele fiind „ba/bi/bu/bo”;
    - `read`: „Cum se citește?”, variantele fiind pronunții;
    - `hear`: „Ascultă și alege cuvântul”, cu capcane `audible=True`;
    - `gr_ro`: „Ce înseamnă?”;
    - `ro_gr`: „Cum se spune în ebraică „…”?”;
    - `match`;
    - `type`: „Scrie în ebraică: „…””;
    - `listen`: „Ascultă și scrie în ebraică”;
    - `listen_build`: versetul, cu `tokens` și `answers`.

    Fiecare exercițiu are `fb`: `gr`, `pron`, `mean` și `audio`.
  - Cuvintele de exersare: forme din VT scrise doar cu literele și vocalele învățate (`graphemes(f) <= învățate`), cu cel puțin una nouă. Trebuie să aibă 2–6 litere, să fie fără maqaf, să nu fie nume proprii și să aibă sens în română. Se iau în ordinea frecvenței, ca `practice_words` din greacă.
  - Validarea (erori care opresc build-ul):
    - un cuvânt din exerciții sau din teorie cu grafeme nepredate;
    - un `vocab` fără sens în română;
    - o lecție fără exerciții.
- `build_hebrew.py`:
  - scrie `unit`, `lesson` (cu `gord`) și `vocab`;
  - scrie `form`, pentru formele din lecții, cu `pron` și `audio`;
  - `lemma.pron` = `pronounce_word(lema)`, iar YHWH rămâne „Adonai”;
  - `lemma.audio` / `form.audio` se completează doar dacă fișierul există în `assets/audio_he`;
  - scrie `tools/out/audio_list_he.json`, în același format ca lista greacă;
  - `meta.lessons` și `meta.exercises` au numerele reale.

- [ ] **Step 1: Write the failing tests** (`test_hebrew_lessons.py`, cu unitatea de test):
  - `test_compiles_fixture`: unitatea de test produce lecții cu id-urile din YAML, `rounds` și `perRound`.
  - `test_letter_exercise`: pentru `בּ`, varianta corectă e „b”, nu există două variante egale, iar `fb.audio` e `letter_bet.ogg`.
  - `test_practice_only_learned`: după `letters: [בּ, ב, מ, ל, א]` + `vowels: [ַ, ָ]`, fiecare cuvânt de exersare are grafemele în setul învățat.
  - `test_untaught_word_is_error`: un `read: שָׁלוֹם` înainte de ש și holam dă eroare.
  - `test_build_writes_lessons`: `build()` pe conținutul real are `lesson` > 0, iar fiecare lesson JSON se poate citi și are `exercises`.
- [ ] **Step 2: Run** testele. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** toată suita Python. Expected: PASS.
- [ ] **Step 5: Commit.** Mesaj: „Ebraica: lecțiile se construiesc din content/he/units”.

### Task 3: Conținutul blocului de citire (`content/he/units/`)

**Files:**
- Create:
  - `content/he/units/h01-alfabetul.yaml`
  - `content/he/units/h02-vocalele.yaml`
  - `content/he/units/h03-primele-cuvinte.yaml`
  - `content/he/units/h04-geneza.yaml`
- Modify: `content/he/glosses.yaml` (sensurile lipsă pentru cuvintele din lecții)

Ordinea (decizia constructorului: cuvinte reale citite cât mai devreme):
- **h01 Alfabetul**: `tag: Citirea`, `base_level: 1`, `typing: false`, `rounds: 3`, `per_round: 12`. Lecțiile:
  1. **Primele litere:** direcția, 22 de consoane, vocalele ca puncte; א בּ ב מ ם ל + patah, qamaț (a).
  2. **Încă cinci litere:** ד ר ה ת שׁ.
  3. **Recapitulare 1**, cu `practice: 12`.
  4. **Litere noi:** נ ן ק ו ז י.
  5. **Literele care se schimbă cu dagheș:** כּ כ ך פּ פ ף.
  6. **Ultimele litere:** ג ח ט ס ע צ ץ שׂ.
  7. **Recapitulare 2**, cu `practice: 14`.
- **h02 Vocalele**: `base_level: 1`, `typing: false`, `rounds: 3`. Lecțiile:
  1. **i și e:** hiriq, țere, segol, plus yod după ele.
  2. **o și u:** holam, וֹ, qubuț, וּ.
  3. **Recapitulare.**
  4. **Vocalele scurte (hataf).**
  5. **Șva și dagheșul:** șva care se aude și șva mut, dagheș tare, mappiq, patah furtiv.
  6. **Recapitulare.**
- **h03 Primele cuvinte**: `base_level: 0`, `typing: true`, `rounds: 2`. Vocabularul vine din Geneza 1:1 și din cuvinte foarte frecvente, toate cu sens în română: H0430 אֱלֹהִים, H8064 שָׁמַיִם, H0776 אֶרֶץ, H1254 בָּרָא, H7225 רֵאשִׁית, H0216 אוֹר, H3117 יוֹם, H4325 מַיִם, H3068 יְהוָה, H1697 דָּבָר, H0001 אָב, H1121 בֵּן. Lecțiile au câte 4–6 cuvinte și exerciții `gr_ro`, `ro_gr`, `hear`, `type` și `match`.
- **h04 Geneza 1:1**:
  1. Lecția `text: "gn 1:1"`: versetul, cuvânt cu cuvânt, cu prefixele (בְּ + רֵאשִׁית, הַ + שָּׁמַיִם, וְ + אֵת, הָ + אָרֶץ), pronunția și Cornilescu. Exercițiile sunt `read`, `hear` și `listen_build` pe tot versetul.
  2. Un **test final** (`isTest`, cu pragul ca la greacă).

Teoria e scurtă, în stilul lecțiilor grecești: un tabel literă | nume | se citește și 1–3 rânduri de explicație. Nu se repetă ce scrie deja în tabel.

- [ ] **Step 1: Write** unitățile.
- [ ] **Step 2: Run** `build_hebrew.py`. Expected:
  - „OK: validarea a trecut.”;
  - raportul `tools/out/report_he.md` arată lecții, exerciții și audio cerut;
  - niciun avertisment „doar N cuvinte de exersare”.
- [ ] **Step 3: Read** raportul și 3 lecții compilate (JSON) cap-coadă. Fiecare exercițiu trebuie să aibă răspuns corect, variante distincte și sens.
- [ ] **Step 4: Commit.** Mesaj: „Ebraica: alfabetul, vocalele, primele cuvinte și Geneza 1:1”.

### Task 4: Vocea ebraică (`tools/audio/`)

**Files:**
- Modify:
  - `tools/audio/generate.py`: `--lang he` citește `tools/out/audio_list_he.json` și scrie în `assets/audio_he`; ștergerea fișierelor nelistate se face doar în folderul limbii;
  - `tools/audio/check_asr.py`: `--lang`;
  - `tools/audio/setup_audio.py`: descărcarea modelelor ebraice;
  - `tools/audio/requirements.txt`.
- Create: `tools/audio/hebrew_voice.py`, cu `synth(text_with_niqqud) -> (samples, sr)`.

Decizii:
- Motorul: checkpoint-ul Piper ebraic Phonikud (`Phonikud/phonikud-tts-checkpoints`, licență „cc-nc”) și fonemizarea `phonikud`. Constructorul citește sursa pachetului instalat și alege una din două variante:
  - (A) `phonemize(text WLC)`;
  - (B) `phonemize(add_diacritics(...))` cu modelul `phonikud-onnx` (MIT), pentru accentul cuvântului.

  Alege varianta cu scorul Whisper mai bun pe cuvintele din Geneza 1:1 și pe numele literelor, și o trece în ledger.
- Textul trimis vocii:
  - YHWH devine `אֲדֹנָי`;
  - o literă se spune prin numele ei;
  - o silabă (בָּ) se spune în propoziția-purtător.
- Propozițiile-purtător sunt în ebraică, cu cuvântul între virgule, ca la greacă. De exemplu: `הַמִּלָּה, {w}, נְכוֹנָה.` și `אֲנִי אוֹמֵר, {w}, וּמַמְשִׁיךְ.`
- Verificarea: Whisper `medium`, cu `language="he"`. Transcrierea și textul așteptat se compară fără vocale (`strip_points`), iar scorurile ajung în `tools/out/audio_check_he.json`. Fișierele cu scor mic apar pe pagina de ascultare (`listen_page.py --lang he`), pe care autorul o ascultă.
- Modelele stau în `tools/audio/models/`, ignorate de git, ca cele grecești.

- [ ] **Step 1: Install and download** (acordul autorului e cerut la aprobarea planului), în `tools/audio/.venv` și `tools/audio/models/he/`:
  - pip: `phonikud` 0.4.1 (cu `colorlog`, `num2words`, `regex`) și `phonikud-onnx` 1.0.6. `onnxruntime` și `tokenizers` sunt deja instalate.
  - Vocile, din `huggingface.co/Phonikud/phonikud-tts-checkpoints`: `model.onnx`, `shaul.onnx` și `michael.onnx` (63,5 MB fiecare), plus `model.config.json` (7 KB).
  - Doar dacă varianta A nu trece: `phonikud-1.0.int8.onnx` (307,8 MB), din `huggingface.co/Phonikud/phonikud-onnx` (MIT).

  Notează în ledger numele, sursa și mărimea fiecăruia.
- [ ] **Step 2: Spike** pe 20 de texte (cuvintele Genezei 1:1, 10 nume de litere, 3 silabe): cele trei voci cu varianta A, apoi, dacă niciuna nu trece, cea mai bună cu varianta B. Se păstrează o singură voce; celelalte fișiere se șterg. Expected: vocea aleasă trece de pragul Whisper pe cel puțin 80% din texte.
- [ ] **Step 3: Implement** `hebrew_voice.py` și `--lang he`. Testul `tools/tests/test_audio_lists.py` verifică:
  - `--lang he` citește lista ebraică și scrie în folderul ebraic;
  - lista greacă nu se atinge.
- [ ] **Step 4: Generate** tot audio-ul ebraic, în fundal. Apoi rulează din nou `build_hebrew.py`, ca să lege `lemma.audio` și `form.audio`. Expected: „lipsă: 0” în raport, sau lista fișierelor slabe pentru pagina de ascultare.
- [ ] **Step 5: Commit** fișierele `.ogg`, codul și `content_he.db`. Mesaj: „Ebraica: vocea pentru litere, cuvinte și Geneza 1:1”.

### Task 5: Scrisul în ebraică (comparare + tastatură)

**Files:**
- Modify: `app/src/main/java/space/skipit/biblion/hebrew/Hebrew.kt`
- Create: `app/src/main/java/space/skipit/biblion/ui/common/HebrewKeyboard.kt`
- Test: `app/src/test/java/space/skipit/biblion/hebrew/HebrewTypingTest.kt`

**Interfaces:**
- Produces:
  - `Hebrew.withFinals(text: String): String`: כ מ נ פ צ de la sfârșitul fiecărui cuvânt devin ך ם ן ף ץ.
  - `Hebrew.consonants(text: String): String`: doar literele, cu formele finale normalizate la cele obișnuite, iar spațiile și maqaf-ul ca un spațiu.
  - `Hebrew.matches(input: String, expected: String, strict: Boolean): Boolean`:
    - modul obișnuit compară `consonants`;
    - modul strict compară literele și toate semnele care schimbă sunetul (vocale, șva, dagheș, punctele ש), fără meteg și te'amim.
  - `@Composable fun HebrewKeyboard(text: String, onChange: (String) -> Unit, modifier: Modifier = Modifier)`:
    - rândurile israeliene standard, fără formele finale (22 de taste): `קראטופ`, `שדגכעיחל`, `זסבהנמצת`;
    - un rând de semne: ַ ָ ֶ ֵ ִ ֹ ֻ ְ ֲ ֱ ֳ ּ ׁ ׂ, afișate pe ◌;
    - ⌫, „spațiu” (care pune formele finale), „șterge tot”.

    Arată ca `GreekKeyboard`.

- [ ] **Step 1: Write the failing tests:**
  - `typedWithoutFinalsMatches`: `matches("שלומ", "שָׁלוֹם", false)` == true.
  - `vowelsIgnoredInNormalMode`: `matches("שָׁלוֹם", "שָׁלוֹם", false)` == true.
  - `strictNeedsVowels`: `matches("שלום", "שָׁלוֹם", true)` == false și `matches("שָׁלוֹם", "שָׁלוֹם", true)` == true.
  - `wrongLetterFails`: `matches("סלום", "שָׁלוֹם", false)` == false.
  - `finalsOnDisplay`: `withFinals("מלכ ארצ")` == „מלך ארץ”.
- [ ] **Step 2: Run** `./gradlew testDebugUnitTest --tests "*HebrewTypingTest*"`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** toată suita Kotlin. Expected: PASS.
- [ ] **Step 5: Commit.** Mesaj: „Tastatura ebraică și verificarea scrisului”.

### Task 6: Lecțiile ebraice în aplicație

**Files:**
- Modify:
  - `ui/common/ScriptText.kt`;
  - `ui/common/Markdown.kt`;
  - `ui/lesson/Exercises.kt`;
  - `ui/lesson/LessonScreen.kt`;
  - `ui/home/HomeScreen.kt`, `ui/grammar/GrammarScreen.kt` (scoate `HEBREW_COMING`);
  - `ui/onboarding/OnboardingScreen.kt`;
  - `ui/settings/SettingsScreen.kt`;
  - `MainActivity.kt`.
- Test: `app/src/test/java/space/skipit/biblion/ui/ScriptSpansTest.kt`

**Interfaces:**
- Consumes: `Hebrew.matches`, `HebrewKeyboard` (Task 5); `LocalLanguage` (partea 1).
- Produces:
  - `fun scriptRuns(text: String): List<IntRange>`: bucățile de text ebraic (U+0590–U+05FF, FB1D–FB4F) dintr-un text amestecat. E pură și se poate testa.
  - `fun withScript(text: String, hebrewFont: FontFamily): AnnotatedString`: pune Ezra SIL pe acele bucăți.
  - `@Composable fun scriptFont(): FontFamily` = `fontOf(LocalLanguage.current)`.

Ce se schimbă:
- În `Exercises.kt` și `LessonScreen.kt`, `fontFamily = Gentium` de pe textele în limba originală devine `scriptFont()`. Așa e pentru `gr`, variantele cu `greekOpts`, perechile, `fb.gr` și jetoanele.
- Textele românești care pot conține ebraică (`why`, `mean`, teoria, rândul de jos) trec prin `withScript`. Pe un rând de 18 sp, ebraica are line height de 1.5.
- Textul ebraic singur (prompt, variantă, jeton) are `TextDirection.Rtl`.
- La scris, în ebraică apar `HebrewKeyboard` și `Hebrew.matches` (cu modul strict din Setări), iar textul scris se arată cu `withFinals`.
- Se scot `HEBREW_COMING` și cele două ramuri care îl foloseau.
- În `OnboardingScreen`, varianta HE „Știu deja alfabetul” are descrierea „Lecțiile despre alfabet și vocale sunt marcate ca terminate (le poți reface oricând).”
- Din amânările părții 1:
  - dialogul de ștergere spune „Ștergi progresul la ${language.label.lowercase()}?”;
  - la schimbarea limbii se oprește audio-ul limbii vechi (`app.audio(old).stop()`).

- [ ] **Step 1: Write the failing test** `ScriptSpansTest`:
  - `scriptRuns("בּ se citește b")` == `[0..1]`;
  - `scriptRuns("fără ebraică")` e gol;
  - `scriptRuns("א și ב")` are 2 bucăți.
- [ ] **Step 2: Run** testul. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** toată suita Kotlin și `assembleDebug`. Expected: PASS.
- [ ] **Step 5: Commit.** Mesaj: „Lecțiile de ebraică în aplicație: literele, vocalele, scrisul”.

### Task 7: Licența vocii, build complet, lista autorului

**Files:**
- Modify:
  - `THIRD_PARTY_NOTICES.md`: §6 Audio primește vocea ebraică aleasă în Task 4, cu licența, setul de date și articolul;
  - textul Despre din `SettingsScreen.kt`.

- [ ] **Step 1: Add** licența vocii ebraice.
- [ ] **Step 2: Build everything:**
  - `build_content.py`: OK, același md5 al listei audio, `content.db` neschimbat;
  - `build_hebrew.py`: OK, „lipsă: 0”;
  - suita Python;
  - `./gradlew testDebugUnitTest installDebug`.
- [ ] **Step 3: Hand over** lista de test a autorului:
  - lecția 1 din Alfabet, cu audio;
  - o lecție de vocale;
  - scrisul cu tastatura ebraică, în modul obișnuit și strict;
  - Geneza 1:1, cu „Ce auzi?”;
  - cartonașele și recapitularea după „Primele cuvinte”;
  - nivelul „Știu deja alfabetul”;
  - greaca neschimbată;
  - pagina de ascultare pentru fișierele slabe.
- [ ] **Step 4: Commit.** Mesaj: „Licența vocii ebraice”.
