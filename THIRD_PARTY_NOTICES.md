# Third-Party Notices

Biblion include date și resurse din sursele de mai jos. Datele au fost pregătite
în proiectul [Verset-Finder](https://github.com/papura-octavian/Verset-Finder) și
convertite pentru Biblion de `tools/build_content.py` în `app/src/main/assets/content.db`
(greaca) și de `tools/build_hebrew.py` în `app/src/main/assets/content_he.db` (ebraica).
Aceleași atribuiri apar în aplicație, în ecranul **Setări → Despre Biblion și surse**,
și în panoul fiecărui cuvânt din **Citire**.

## 1. Textul grecesc al Noului Testament: Nestle 1904

- **Text:** Eberhard Nestle, *Novum Testamentum Graece* (1904), text de bază realizat
  de Diego Renato dos Santos, prin https://github.com/biblicalhumanities/Nestle1904
  (`morph/Nestle1904.csv`).
- **Statut:** textul Nestle 1904 este în **domeniul public**.
- **Modificări:** câteva versete realiniate la versificarea KJV/RCCV (Fapte 19:40–41,
  2 Corinteni 13:12–14, 3 Ioan 14–15, Apocalipsa 12:18/13:1); finalul scurt al lui
  Marcu nu este inclus. În Biblion se păstrează doar Noul Testament.

## 2. Lemele și morfologia: adnotările Nestle1904

- **Sursă:** https://github.com/biblicalhumanities/Nestle1904 (Ulrik Sandborg-Petersen
  și colaboratorii).
- **Licență:** **CC0 1.0** (domeniu public).
- **Modificări:** codurile morfologice (sistemul Robinson) sunt traduse în descrieri
  în limba română de `tools/morph.py`.

## 3. Lexiconul: STEPBible TBESG

- **Sursă:** STEPBible, „Translators Brief lexicon of Extended Strongs for Greek”
  (TBESG), Tyndale House, Cambridge, https://github.com/STEPBible/STEPBible-Data.
- **Licență:** **Creative Commons Attribution 4.0 (CC BY 4.0)**,
  https://creativecommons.org/licenses/by/4.0/
- **Modificări:** păstrate doar lemele din NT; sensurile scurte traduse în română
  (Verset-Finder, `scripts/data/glosses-ro.tsv`); câteva sensuri completate sau
  scurtate în `content/glosses.yaml`; explicațiile de fond în română
  (`scripts/data/explicatii-ro.txt`) sunt scrise de autorul Verset-Finder.

## 4. Traducerea românească: Cornilescu (RCCV)

- **Traducere:** Romanian Corrected Cornilescu Version (RCCV), ediția corectată a
  traducerii Dumitru Cornilescu (1924), versiunea 2013-09-09.
- **Sursă:** eBible.org (`ron-rccv`).
- **Statut:** **domeniu public**: conform eBible.org, textul „is in the public domain
  and may be copied and distributed freely”.
- **Modificări:** în Biblion se păstrează doar Noul Testament; literele ş/ţ (cu
  sedilă) sunt înlocuite cu ș/ț (cu virgulă).

## 5. Fontul: Gentium Plus

- **Font:** Gentium Plus 6.200, SIL International, https://software.sil.org/gentium/
- **Licență:** **SIL Open Font License 1.1**; textul licenței e în
  `licenses/OFL-GentiumPlus.txt`.

## 6. Audio

Audio-ul (litere, vocabular, Ioan 1:1-5) este generat local, o singură dată, cu
`tools/audio/generate.py`. Vocea folosită și licența ei sunt scrise în
`tools/out/audio_manifest.json` după generare. Detalii și comparația vocilor:
README, secțiunea „Audio”.

- **Vocea:** Piper `el_GR-joy-medium` (https://huggingface.co/rhasspy/piper-voices),
  antrenată pe înregistrările vorbitoarei **Chara Kaltsou**, licență
  **Creative Commons Attribution-NonCommercial 4.0 (CC BY-NC 4.0)**,
  https://creativecommons.org/licenses/by-nc/4.0/
- **Consecință:** fișierele audio din `app/src/main/assets/audio/` sunt sub CC BY-NC 4.0,
  nu sub MIT. Biblion e gratuit și fără reclame, deci folosirea e necomercială. Cine
  refolosește proiectul comercial trebuie să regenereze audio-ul cu altă voce
  (`tools/audio/generate.py --voice espeak`).
- Motorul Piper (`piper-tts`, GPL-3.0) e folosit doar pe PC-ul autorului și nu e inclus
  în aplicație.

### Audio în ebraică

Audio-ul ebraic (literele, cuvintele, Geneza 1:1) e generat local cu
`tools/audio/generate.py --lang he`; vocea și licența sunt scrise în
`tools/out/audio_manifest_he.json`.

- **Vocea:** checkpoint-ul Piper `model.onnx` din proiectul Phonikud
  (https://huggingface.co/Phonikud/phonikud-tts-checkpoints, https://github.com/thewh1teagle/phonikud-tts),
  licență **CC BY-NC 4.0**, cu restricția suplimentară a autorilor: doar pentru uz
  educațional și cercetare academică. Biblion e gratuit, fără reclame, și educațional.
- **Setul de date:** autorii nu precizează pe ce înregistrări a fost antrenat acest
  checkpoint; proiectul Phonikud folosește corpusurile ILSpeech și SASPEECH, ambele
  cu licență necomercială.
- **Fonemizarea:** `phonikud` (licență CC BY 4.0), folosit doar pe PC-ul autorului.
- **Articolul:** Y. Kolani, M. Melichov, C. Calev, M. Alper, „Phonikud: Overcoming
  Phonetic Underspecification for Hebrew Text-To-Speech”, 2025, arXiv:2506.12311.
- **Consecință:** fișierele din `app/src/main/assets/audio_he/` sunt sub aceeași licență
  necomercială, doar pentru uz educațional.

## 7. Sunetele de răspuns

`app/src/main/assets/sfx/correct.ogg` și `wrong.ogg` sunt create de autorul Biblion
(sursele: `tools/audio/sfx-src/`) și se distribuie sub aceeași licență ca proiectul (MIT).

## 8. Desenele cuvintelor

`app/src/main/assets/img/*.webp` sunt generate local cu modelul **FLUX.2 [klein] 4B**
(Black Forest Labs, https://huggingface.co/black-forest-labs/FLUX.2-klein-4B), licență
**Apache 2.0**. Modelul nu e inclus în aplicație; desenele se distribuie sub aceeași licență
ca proiectul (MIT).

## 9. Textul ebraic al Vechiului Testament: WLC și OSHB

- **Text:** Westminster Leningrad Codex (WLC 4.20), prin Open Scriptures Hebrew Bible,
  https://github.com/openscriptures/morphhb (folderul `wlc/`).
- **Licență text:** **domeniu public**.
- **Leme și morfologie:** OSHB (Open Scriptures Hebrew Bible), licență **Creative Commons
  Attribution 4.0 (CC BY 4.0)**, https://creativecommons.org/licenses/by/4.0/
- **Modificări:** accentele de cantilație și meteg-ul eliminate (vocalele păstrate), la
  ketiv/qere se afișează qere, versetele renumerotate ca în Cornilescu (KJV), în
  Verset-Finder; codurile morfologice explicate în română de `tools/hebrew_morph.py`;
  prepozițiile cu sufix (בּוֹ, לוֹ) primesc lemele proprii `Hp-b`, `Hp-l`, `Hp-k`, `Hp-i`.

## 10. Lexiconul ebraic: STEPBible TBESH

- **Sursă:** STEPBible, „Translators Brief lexicon of Extended Strongs for Hebrew”
  (TBESH), Tyndale House, Cambridge, https://github.com/STEPBible/STEPBible-Data.
- **Licență:** **Creative Commons Attribution 4.0 (CC BY 4.0)**.
- **Modificări:** păstrate doar lemele din VT; sensurile scurte traduse în română
  (Verset-Finder); transliterarea scrisă cu litere românești; câteva sensuri pot fi
  completate în `content/he/glosses.yaml`.

## 11. Fontul ebraic: Ezra SIL

- **Font:** Ezra SIL 2.51, SIL International, https://software.sil.org/ezra/
- **Licență:** **SIL Open Font License 1.1**; așezarea semnelor (Hebrew layout
  intelligence) © Ralph Hancock și John Hudson, licență **MIT**. Textul ambelor licențe
  e în `licenses/OFL-MIT-EzraSIL.txt`.

## 12. Cântările din Scriptură

- **Ce e în aplicație:** doar textul biblic al cântărilor (WLC, vezi secțiunea 9), așezat
  pe rânduri după cum se cântă, cu pronunția și audio-ul vocii Phonikud (secțiunea 6).
  Versurile se potrivesc automat cu cuvintele din WLC; nimic nu e adăugat la text.
- **Înregistrările** nu sunt incluse. Ele aparțin artiștilor (Barry și Batya Segal:
  „Hallelu Et Adonai”, Psalmul 117; „Rejoice, Daughter of Zion”, Țefania 3:14–17).
  Butonul „Ascultă cântarea” deschide linkul oficial de pe YouTube, în afara aplicației.

## 13. Biblioteci Android

AndroidX (Jetpack Compose, Room, DataStore, Navigation, Lifecycle, Media3 ExoPlayer),
licență **Apache 2.0**.
