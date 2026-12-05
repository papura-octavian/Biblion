# Ebraica, partea 3: Cântări din Scriptură și v2.0.0 — plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** în ebraică, Citire începe cu banda „Cântări din Scriptură” (Psalmul 117 și Țefania 3:14–17). Fiecare cântare are pagina ei, cu versurile pe rânduri din cuvintele WLC, linkul YouTube oficial deschis în afara aplicației și lecția „Învață versurile”. Apoi release-ul v2.0.0.

**Architecture:**
- `content/he/songs.yaml` ține, pentru fiecare cântare, versurile autorului (fără vocale, pe secțiuni, cu ×2) și pasajul biblic. Un aliniator nou, `tools/hebrew_songs.py`, potrivește fiecare cuvânt cântat cu un cuvânt WLC din pasaj. Rezultatul are forma cu vocale, versetul și poziția cuvântului. Nimic nu se inventează: un cuvânt fără pereche oprește build-ul.
- `build_hebrew.py` scrie tabelul `song` în `content_he.db` și lecțiile „Învață versurile” (unitatea `hs`, tag „Cântări”), compilate cu `HebrewCourse`.
- Aplicația: `ContentDb.songs()`, `SongScreen`, banda din Citire, foaia cuvântului de la Citire (`loadWordDetail` + `WordSheet`) și un `Intent.ACTION_VIEW` pentru YouTube.

**Tech Stack:** Python 3 (`tools/.venv`), PyYAML, SQLite; Piper/Phonikud (audio); Kotlin, Jetpack Compose.

**Spec:** `docs/superpowers/specs/2026-12-05-ebraica-design.md`, secțiunea „Cântări din Scriptură” și „Ce intră în v2.0.0”.

**Părțile 1 și 2** sunt pe ramura `ebraica`. Push pe `main` doar cu acordul autorului, la Task 3.

## Global Constraints

- Aceleași constrângeri ca la partea 2: româna cu diacritice, comentariile fără diacritice, greaca neschimbată (md5 `8927070198b9bb36bd82e3393f4b06c9` pentru `tools/out/audio_list.json`, `content.db` identic), fără gamificare, niciun cuvânt nepredat.
- Înregistrările cântărilor nu intră în aplicație. Linkul YouTube se deschide în afara aplicației (Intent), doar de pe canalul oficial al artistului. Fără link oficial, cântarea apare fără buton.
- Rețeaua: aplicația nu încarcă nimic singură; permisiunea INTERNET rămâne doar pentru actualizări.
- Versurile nu se copiază în chat sau în documentație; în `songs.yaml` stau doar ca text de validare (sunt cuvinte biblice din WLC).
- ה׳ din versuri e יְהוָה (citit „Adonai”).
- Commit-uri pe `ebraica`; release-ul v2.0.0: commit cu `[major]` pe `main`, doar după „da” de la autor.

## Review Focus

1. **Un cuvânt cântat în altă ortografie** (ebraica modernă scrie אלוהיך, גיבור, יושיע, cu ו/י în plus) găsește totuși cuvântul WLC corect; un cuvânt care nu e în pasaj oprește build-ul cu un mesaj clar. Test: `test_align_plene_spelling`, `test_align_unknown_word_fails`.
2. **Refrenul repetat** apare complet o singură dată; după aceea doar titlul „Refren” (și „×2” unde e cazul). Test: `test_refrain_written_once`.
3. **Cântarea fără link** nu are butonul „Ascultă cântarea”. Test: `SongTest.noLinkNoButton` (modelul `Song.hasLink`).
4. **Cuvântul apăsat** pe pagina cântării arată aceeași foaie ca în Citire (lema și sensul versetului lui, nu al altui verset). Test: `test_song_words_keep_verse_position`.
5. **Greaca neschimbată:** md5-urile și ecranul Citire grecesc fără bandă.

---

### Task 1: Cântările în conținut (`tools/hebrew_songs.py`)

**Files:**
- Create: `content/he/songs.yaml`, `tools/hebrew_songs.py`, `tools/tests/test_hebrew_songs.py`
- Modify: `tools/build_hebrew.py`, `tools/hebrew_lessons.py` (o metodă pentru lecția cântării)

**Interfaces:**
- Produces:
  - `align(lyrics_line: str, passage: list[tuple[ref, list[str]]]) -> list[dict]`: pentru fiecare cuvânt cântat, `{"gr": forma WLC, "v": "zp 3:14", "i": poziția în verset}`. Compară literele fără vocale, cu finalele normalizate, cu ו/י ignorate dacă altfel nu se potrivește; ה׳ = יהוה; un cuvânt WLC cu maqaf se poate potrivi cu două cuvinte cântate lipite (הללויה = הַלְלוּ־יָהּ). Caută întâi după ultimul cuvânt potrivit, apoi în tot pasajul.
  - Tabelul `song(id, ord, title, ref, youtube, lesson, first, json)`; `json` = `{"sections": [{"title": "Refren", "repeat": 2, "short": false, "lines": [{"words": [...], "pron": "...", "audio": "song_..."}], "verses": ["zp 3:14", ...]}]}`. `short: true` = refrenul repetat (pe ecran doar titlul).
  - Lecțiile `hs01` (Psalmul 117) și `hs02` (Țefania 3:14–17) în unitatea `hs` „Cântări din Scriptură”, tag „Cântări”: cuvintele noi ale cântării (cu sens), citirea și ascultarea fiecărui rând, construirea rândului din cuvinte.
  - Audio: `form_*` pentru cuvinte (ca până acum) și `song_<id>_<n>.ogg` pentru fiecare rând distinct.

- [ ] **Step 1: Write the failing tests** în `test_hebrew_songs.py`:
  - `test_align_plene_spelling`: rândul „ה׳ אלוהיך בקרבך” pe Țefania 3:14–17 dă formele יְהוָה, אֱלֹהַיִךְ, בְּקִרְבֵּךְ, din 3:17.
  - `test_align_unknown_word_fails`: un cuvânt care nu e în pasaj ridică `ValueError` cu cuvântul în mesaj.
  - `test_align_maqaf_joined`: „הללויה” pe Psalmul 117 dă două cuvinte, הַלְלוּ și יָהּ, din 117:2.
  - `test_refrain_written_once`: în Țefania, prima secțiune „Refren” are rânduri, următoarele au `short: true` și nu au rânduri.
  - `test_song_words_keep_verse_position`: אַל־תִּירָאִי din Țefania 3:15 (cântat) vine din 3:16.
  - `test_song_lesson_teaches_song_words`: lecția `hs02` compilează fără erori, iar toate cuvintele din exercițiile ei sunt din cântare sau deja predate.
- [ ] **Step 2: Run** `cd tools && .venv/Scripts/python -m unittest tests.test_hebrew_songs`. Expected: FAIL.
- [ ] **Step 3: Implement** aliniatorul, `songs.yaml` (structurile date de autor; linkurile date de autor, fără parametrii de urmărire: Psalmul 117 = `https://music.youtube.com/watch?v=k24o2WnJhtw`, Țefania = `https://music.youtube.com/watch?v=N4Ygp9B6B7Q`), tabelul și lecțiile.
- [ ] **Step 4: Generate** audio-ul nou (`generate.py --lang he`) și rulează din nou `build_hebrew.py`. Expected: „lipsă: 0”, validarea OK, toată suita Python OK.
- [ ] **Step 5: Commit.** Mesaj: „Cântări din Scriptură: Psalmul 117 și Țefania 3:14–17”.

### Task 2: Cântările în aplicație

**Files:**
- Create: `app/src/main/java/space/skipit/biblion/ui/reader/SongScreen.kt`, `app/src/test/java/space/skipit/biblion/data/SongTest.kt`
- Modify: `data/Models.kt` (`Song`, `SongSection`, `SongLine`, `SongWord` + `Song.fromJson`), `data/ContentDb.kt` (`songs()`, `song(id)`, `verse(ref)`), `ui/reader/ReaderScreen.kt` (banda), `MainActivity.kt` (ruta `song/{id}`)

**Interfaces:**
- Consumes: tabelul `song` (Task 1); `loadWordDetail`, `WordSheet`, `HebrewWords` (partea 1).
- Produces: `Song.fromJson(json: String): Song`, `Song.hasLink: Boolean`.

Ce se vede:
- În ebraică, sus în Citire: „Cântări din Scriptură” și o bandă orizontală de carduri (începutul în ebraică, titlul în română, referința). În greacă nu apare nimic.
- Pagina cântării: titlul, referința, „▶ Ascultă cântarea” (doar cu link; deschide YouTube în afara aplicației), apoi secțiunile: titlul („Refren”, „Strofa 1”, „×2”), rândurile (ebraica, apăsabilă pe cuvinte, cu difuzor pe rând; dedesubt cum se citește), iar sub fiecare secțiune textul Cornilescu al versetelor ei. Jos: „Învață versurile” deschide lecția cântării.

- [ ] **Step 1: Write the failing test** `SongTest`: `parsesSections` (titluri, repeat, short), `noLinkNoButton` (`hasLink` fals pentru `youtube` gol), `wordsKeepVerse` (`v` și `i` citite corect).
- [ ] **Step 2: Run** `./gradlew testDebugUnitTest --tests "*SongTest*"`. Expected: FAIL.
- [ ] **Step 3: Implement** modelul, interogările, banda, `SongScreen` și ruta.
- [ ] **Step 4: Run** toată suita Kotlin și `assembleDebug`. Expected: PASS.
- [ ] **Step 5: Commit.** Mesaj: „Pagina cântării: versurile, sensul cuvintelor și lecția”.

### Task 3: v2.0.0

**Files:**
- Modify: `README.md` (ebraica, cântările), `THIRD_PARTY_NOTICES.md` (nota despre cântări: doar text biblic, înregistrările pe YouTube, la artiști).

- [ ] **Step 1: Build everything:** `build_content.py` (md5-urile grecești neschimbate), `build_hebrew.py` („lipsă: 0”), suita Python, `./gradlew testDebugUnitTest installDebug`.
- [ ] **Step 2: Hand over** lista de test a autorului (cântările, banda doar în ebraică, linkurile, lecțiile, greaca).
- [ ] **Step 3: Commit** pe `ebraica`. Mesaj: „Ebraica în Biblion: citirea, Vechiul Testament și cântările”.
- [ ] **Step 4: După „da” de la autor:** merge în `main` cu un commit care conține `[major]`, push. Expected: release-ul v2.0.0 pe GitHub.
