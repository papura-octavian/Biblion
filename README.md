# Biblion

**Βιβλίον**: o aplicație Android gratuită și open-source în care vorbitorii de limba română învață
greaca koine a Noului Testament și ebraica Vechiului Testament, de la alfabet până la citirea directă a textului.
Limba se alege din titlul ecranului principal (Greacă / Ebraică); progresul fiecărei limbi e separat.

- Lecții scurte, complet în română, fără XP, serii de zile sau alte mecanisme de motivare. Nicio lecție nu e blocată: există un drum sugerat („Continuă”), dar poți deschide orice lecție.
- 16 unități, 121 de lecții, ~3000 de exerciții, cu propoziții construite din cuvintele învățate, cu buton „De ce?” la fiecare.
- **Lecțiile cu cuvinte noi sunt un parcurs** (în greacă; în ebraică deocamdată lecțiile de cuvinte din „Primele cuvinte”, fără propoziții): fiecare cuvânt nou e prezentat pe un panou (cuvântul, cum se citește, ce înseamnă, poza, audio), apoi revine de mai multe ori, de fiecare dată altfel: ce înseamnă, ascultă și alege, cum se spune, poza, scrie-l. Teoria apare pe panouri între exerciții, cuvintele din lecțiile trecute revin, iar spre final vin propoziții din două părți („Ioan îl cheamă pe rob, iar Pavel șade pe drum”). Un parcurs are de obicei 30–40 de exerciții.
- Celelalte lecții (alfabetul, accentele, textele, gramatica fără cuvinte noi) se fac în runde (2 sau 3), cu alte exerciții la fiecare rundă. Ultimele unități citesc versete cunoscute în original: „Eu sunt” din Ioan, Fericirile, Romani 6:23, Filipeni 4:4, Matei 11:28.
- **Teste cu notă**: testul de la sfârșitul unității dă o notă de la 1 la 10 și arată pe ce părți ai greșit (citirea, sensul cuvintelor, ascultarea, scrisul, gramatica). Nota doar îți arată cât știi: testul e făcut oricum, nu blochează nimic, iar pe ecranul principal rămâne cea mai bună notă.
- **Ghid de gramatică** (în greacă și în ebraică): ce sunt cazurile și la ce folosește fiecare, articolul, declinările cu tabele (λόγος, ἔργον, γραφή, πατήρ, ὄνομα...), timpurile verbale explicate pe înțeles, cu tabelele lui λύω și εἰμί; în ebraică genul și numărul, articolul și prefixele, forma construită, sufixele pronominale și verbul (perfect și imperfect).
- **Pronunția erasmică** (cea predată la ITP București), în lecții și în audio.
- După fiecare răspuns: un sunet scurt, cuvântul cu pronunția, sensul și audio-ul lui.
- **Desene** pentru cuvintele concrete (ușă, mare, pâine, a mânca...) și exerciții cu ele: „Care este ἡ θύρα?”, „Ce auzi?”, articolul sub desen, „βλέπω τὴν θάλασσαν; ναί / οὔ”. Desenele sunt generate local, pe calculator (vezi [4.5](#45-desenele-cuvintelor)).
- Vocabular: cele mai frecvente 150 de leme din NT + toate lemele din Ioan 1:1-5 (162 de leme), cu recapitulare prin repetiție spațiată (Leitner).
- Citire asistată: tot Noul Testamentul (Nestle 1904); atingi un cuvânt și vezi lema, sensul, analiza gramaticală în română și audio. Opțional, Cornilescu sub fiecare verset.
- **Ebraica** (din v2.0.0): 7 unități, 40 de lecții (7 dintre ele cu versurile cântărilor, câte una pe strofă sau refren; altele cu Geneza 1:1–5, Psalmul 23:1, binecuvântarea preoțească și Șema Israel): literele, vocalele, cuvintele și scrisul cu tastatura ebraică din aplicație, cu **pronunția israeliană modernă**. Citire asistată în tot Vechiul Testament (WLC), cu lema, sensul și analiza OSHB în română la fiecare cuvânt.
- **Cântări din Scriptură** (în ebraică): Psalmul 117 și Țefania 3:14–17, așa cum le cântă Barry și Batya Segal. Pagina cântării arată versurile rând cu rând, din cuvintele textului biblic (fiecare cuvânt se poate atinge), cum se citesc, Cornilescu sub fiecare strofă și lecția „Învață versurile”. Înregistrările nu sunt în aplicație: butonul „Ascultă cântarea” deschide YouTube, în afara aplicației.
- **Complet offline**: fără cont, server, reclame sau urmărire. Lecțiile, textul și audio sunt în aplicație. Internetul e folosit doar ca să verifice, la fiecare deschidere, dacă a apărut o versiune nouă pe GitHub și s-o descarce dacă vrei (se poate opri din Setări → Actualizări).

Licență: [MIT](LICENSE). Datele au licențele lor: vezi [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

## Cuprins

1. [Ce instalezi (o singură dată)](#1-ce-instalezi-o-singură-dată)
2. [Construiește aplicația (APK de test)](#2-construiește-aplicația-apk-de-test)
3. [Pipeline-ul de date (conținutul)](#3-pipeline-ul-de-date-conținutul)
4. [Pipeline-ul audio](#4-pipeline-ul-audio)
5. [Semnarea și publicarea APK-ului](#5-semnarea-și-publicarea-apk-ului)
6. [Cum adaugi sau modifici lecții](#6-cum-adaugi-sau-modifici-lecții)
7. [Structura proiectului și decizii tehnice](#7-structura-proiectului-și-decizii-tehnice)
8. [Probleme deschise](#8-probleme-deschise)

Toate comenzile de mai jos se scriu în **PowerShell**, în folderul proiectului
(`C:\Users\kebul\source\repos\Biblion`). Deschizi PowerShell acolo din Explorer:
**Fișier → Deschideți Windows PowerShell**, sau din Windows Terminal cu `cd`.

---

## 1. Ce instalezi (o singură dată)

| Unealtă | De ce | Cum |
|---|---|---|
| **JDK 21 sau mai nou** | compilează aplicația | `winget install EclipseAdoptium.Temurin.21.JDK` (merge și JDK 25, deja instalat pe PC) |
| **Android SDK** | uneltele Android | fie **Android Studio** (`winget install Google.AndroidStudio`), fie doar uneltele din linia de comandă, vezi mai jos |
| **Python 3.12+** | pipeline-ul de date și audio | `winget install Python.Python.3.13` |
| **Git** | codul | deja instalat |

**Android SDK fără Android Studio** (varianta folosită pe acest PC):

1. Descarcă „Command line tools only” pentru Windows de pe https://developer.android.com/studio#command-tools.
2. Dezarhivează-l în `%LOCALAPPDATA%\Android\Sdk\cmdline-tools\latest` (în `latest` trebuie să fie folderele `bin` și `lib`).
3. Acceptă licențele:

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\cmdline-tools\latest\bin\sdkmanager.bat" --licenses
```

4. Spune-i proiectului unde e SDK-ul: creează fișierul `local.properties` în folderul proiectului, cu un singur rând:

```
sdk.dir=C\:/Users/kebul/AppData/Local/Android/Sdk
```

Cu Android Studio, acest fișier se creează singur când deschizi proiectul.
Gradle descarcă automat restul (platforma Android, build-tools) la primul build.

**Python pentru pipeline** (o singură dată):

```powershell
py -3.13 -m venv tools\.venv
```

```powershell
tools\.venv\Scripts\python -m pip install pyyaml
```

---

## 2. Construiește aplicația (APK de test)

```powershell
.\gradlew.bat assembleDebug
```

APK-ul apare în `app\build\outputs\apk\debug\app-debug.apk`. Primul build durează câteva minute (descarcă Gradle și bibliotecile).

**Instalare pe telefon prin USB**: activează pe telefon *Opțiuni dezvoltator → Depanare USB*, conectează telefonul, apoi:

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" install -r app\build\outputs\apk\debug\app-debug.apk
```

Poți și să copiezi APK-ul pe telefon și să-l deschizi de acolo (telefonul cere permisiunea de a instala aplicații din surse necunoscute).

Conținutul (`content.db`) și audio-ul sunt deja în repo, deci **nu trebuie** să rulezi pipeline-ul ca să construiești aplicația.

---

## 3. Pipeline-ul de date (conținutul)

Pipeline-ul citește datele din Verset-Finder (fără să modifice nimic acolo), compilează lecțiile din `content/` și scrie `app\src\main\assets\content.db`.

```powershell
tools\.venv\Scripts\python tools\build_content.py
```

Implicit, datele se citesc din `C:\Users\kebul\source\repos\Verset-Finder`. Pentru altă cale:

```powershell
$env:VERSET_FINDER = "D:\alt\folder\Verset-Finder"; tools\.venv\Scripts\python tools\build_content.py
```

Comanda face și **validarea**. Dacă ceva nu e în regulă, afișează erorile și se oprește cu cod de eroare:

- fiecare cuvânt grecesc din lecții (exerciții și teorie) există în Nestle 1904 sau ca lemă în lexicon (formele de paradigmă care nu apar în NT, ca λύομεν, trebuie declarate explicit în `allow:`);
- fiecare analiză gramaticală afișată e calculată din codul morfologic Nestle1904 al formei; la verbe, terminația e verificată și față de cod;
- tot vocabularul v1 (top 150 + Ioan 1:1-5) e predat într-o lecție, o singură dată;
- cu `--check-audio`, fiecare fișier audio cerut există:

```powershell
tools\.venv\Scripts\python tools\build_content.py --check-audio
```

Raportul complet apare în `tools\out\report.md` (dimensiuni, tipuri de exerciții, leme fără sens în română).

**Ce face pipeline-ul:**

| Fișier | Rol |
|---|---|
| `tools/vfdata.py` | citește `original.json`, `original-words.json`, `lexicon.json`, `rccv.json` din Verset-Finder; păstrează doar NT |
| `tools/morph.py` | coduri morfologice (Robinson) → română: `N-GSM` → „substantiv, masculin, genitiv, singular” |
| `tools/greek.py` | pronunția erasmică (ἀγάπη → agápē) și rescrierea textului pentru vocea TTS |
| `tools/lessons.py` | compilează lecțiile YAML în exerciții concrete, cu explicațiile „De ce?” |
| `tools/build_content.py` | scrie `content.db`, lista pentru audio și raportul; validează |

**Ebraica** are pipeline-ul ei, cu aceeași schemă și aceeași validare. Scrie `app\src\main\assets\content_he.db` și `tools\out\report_he.md`:

```powershell
tools\.venv\Scripts\python tools\build_hebrew.py
```

| Fișier | Rol |
|---|---|
| `tools/hebrew.py` | literele, vocalele, șva, pronunția israeliană modernă și rescrierea pentru voce |
| `tools/hebrew_morph.py` | codurile morfologice OSHB → română |
| `tools/hebrew_lessons.py` | compilează lecțiile din `content/he/units/` |
| `tools/hebrew_songs.py` | potrivește versurile din `content/he/songs.yaml` cu cuvintele WLC din pasaj; un cuvânt cântat care nu e în pasaj oprește build-ul |
| `tools/build_hebrew.py` | scrie `content_he.db` (cu tabelul `song`), lista audio și raportul; validează |

O cântare nouă se adaugă în `content/he/songs.yaml`: titlul, artistul, pasajul („zp 3:14-17”), linkul YouTube oficial (fără parametri de urmărire) și versurile pe secțiuni (`[Refren x2]`, apoi rândurile). Versurile se scriu fără vocale, ca în ebraica modernă; ה׳ înseamnă numele divin.

---

## 4. Pipeline-ul audio

Audio-ul se generează **o singură dată**, local, gratuit, pe PC. În aplicație nu există TTS și nici rețea: doar fișiere Opus incluse în APK (~400 de fișiere, ~1,5 MB).

### 4.1. Instalare (o singură dată)

```powershell
py -3.13 -m venv tools\audio\.venv
```

```powershell
tools\audio\.venv\Scripts\python -m pip install piper-tts
```

```powershell
tools\audio\.venv\Scripts\python tools\audio\setup_audio.py
```

`setup_audio.py` descarcă în `tools\audio\` (ignorat de git): vocile Piper grecești, eSpeak-NG (extras din MSI, fără instalare în Windows) și ffmpeg.

### 4.2. Compară vocile și alege

```powershell
tools\audio\.venv\Scripts\python tools\audio\generate.py --compare
```

```powershell
tools\.venv\Scripts\python tools\audio\listen_page.py --compare
```

Deschide `tools\out\listen_compare.html` în browser: aceleași 18 texte (litere, cuvinte, Ioan 1:1/3/5) cu fiecare voce.

| Voce | Calitate | Licență | Concluzie |
|---|---|---|---|
| **Piper `el_GR-joy-medium`** | cea mai naturală (vorbitoare nativă, 22 kHz) | **CC BY-NC 4.0** (Chara Kaltsou) | **aleasă**: permisă într-o aplicație gratuită, fără reclame; audio-ul nu e sub MIT |
| Piper `el_GR-rapunzelina-low` | defectă pe texte scurte | set de date CC0 | **exclusă**: pentru litere și cuvinte izolate produce câteva secunde de zgomot (merge doar pe propoziții) |
| eSpeak-NG | robotică | program GPL-3.0; sunetul generat nu e acoperit de GPL | doar rezervă |
| Coqui XTTS-v2 | — | CPML (necomercial) | **exclusă**: nu are limba greacă |
| Meta MMS-TTS (`mms-tts-ell`) | bună | **CC BY-NC 4.0**, cere PyTorch (câțiva GB) | neevaluată din cauza licenței NC (aceeași problemă ca joy) |

### 4.3. Cum se generează cuvintele izolate

Vocile Piper sunt antrenate pe propoziții: o literă sau un cuvânt sintetizat singur iese stâlcit („άλφα” se aude „α, ναι, ναι”). De aceea `generate.py` pune fiecare text scurt într-o propoziție-purtător, între virgule („Η λέξη, **λόγος**, είναι σωστή.”), îl decupează între pauze și îl verifică automat cu **Whisper** (recunoaștere vocală offline): păstrează cel mai bun din până la 6 încercări. Propozițiile și versetele se sintetizează direct.

Pentru verificare se instalează o dată (modelul Whisper „medium”, ~1,5 GB, se descarcă la prima rulare):

```powershell
tools\audio\.venv\Scripts\python -m pip install faster-whisper
```

Scorurile ajung în `tools\out\audio_check.json`, iar pagina de ascultare pune primele fișierele cu scor mic (roșu), de verificat cu urechea. Un fișier anume se poate regenera cu `--only lemma_G3056.ogg`.

### 4.4. Generează tot audio-ul aplicației

```powershell
tools\audio\.venv\Scripts\python tools\audio\generate.py --force
```

(altă voce: `--voice espeak`, fără restricții de licență). Generatorul semnalează fișierele cu durată suspectă (un cuvânt de câteva secunde = voce defectă). Apoi leagă audio-ul de conținut și verifică:

```powershell
tools\.venv\Scripts\python tools\build_content.py --check-audio
```

Fișierele au nume deterministe: `letter_alpha.ogg`, `combo_gaga.ogg` (γγ), `lemma_G3056.ogg` (λόγος), `form_<hash>.ogg` (forme flexionate), `verse_jo_1_1.ogg`, `sent_<hash>.ogg` (propoziții din exerciții). Manifestul cu vocea și licența: `tools\out\audio_manifest.json`.

**Verificare manuală a pronunției**, pentru tot audio-ul din aplicație:

```powershell
tools\.venv\Scripts\python tools\audio\listen_page.py
```

Deschide `tools\out\listen.html`: fiecare text are pronunția scrisă (cea din lecții) lângă audio, plus căutare.

### 4.5. Desenele cuvintelor

Desenele sunt generate **local**, pe placa video, cu modelul **FLUX.2 [klein] 4B** (Black Forest Labs, licență Apache 2.0: desenele se pot folosi liber). Merge pe o placă NVIDIA cu 8 GB și ~24 GB RAM (modelul urcă pe placă pe bucăți). Ce să deseneze pentru fiecare cuvânt scrie în `content/images.yaml`, în engleză; stilul (desen plat, simplu, fundal deschis, fără text) și, când apar oameni, „haine lungi, modeste, din vremea biblică” se adaugă automat.

Instalare (o singură dată):

```powershell
py -3.13 -m venv tools\images\.venv
tools\images\.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
tools\images\.venv\Scripts\python -m pip install diffusers transformers accelerate sentencepiece protobuf pillow pyyaml huggingface_hub
```

Generează 4 variante pe cuvânt (prima dată descarcă modelul, ~16 GB, în `tools\images\models\`):

```powershell
tools\images\.venv\Scripts\python tools\images\generate.py
```

Deschide `tools\out\images_review.html`, alege câte un desen pe cuvânt (sau „fără poză”), apasă „Copiază alegerile” și salvează textul într-un fișier, de exemplu `alegeri.txt`. Apoi:

```powershell
tools\images\.venv\Scripts\python tools\images\generate.py --apply alegeri.txt
tools\.venv\Scripts\python tools\build_content.py
```

Desenele alese ajung în `app/src/main/assets/img/<cheie>.webp` (640×480); exercițiile cu desene se fac automat pentru cuvintele care au desen. Ca să refaci un singur cuvânt: `generate.py --only θύρα --n 6`.

**Pronunția** e **erasmică**, aceeași în lecții și în audio: β = b, γ = g (γγ = ng, γκ = nk, γχ = nh, γξ = nx), δ = d, η = ē, θ = th, υ = ü, χ = h, ω = ō; αι = ai, ει = ei, οι = oi, υι = üi, ου = u, αυ = au, ευ = eu; spiritul aspru = h; iota subscris nu se citește. Toate regulile sunt într-un singur loc, în `tools/greek.py`.

**Cum vorbește o voce greacă modernă erasmic**: vocile TTS vorbesc greaca de azi (η = i, β = v). De aceea textul e rescris înainte de sinteză cu litere pe care vocea modernă le citește ca în pronunția erasmică: η → ε, β → μπ, δ → ντ, αι → αϊ, ει → εϊ, υ → ιου, spiritul aspru → χ, γ înainte de e/i → γκ. Exemplu: ἀγάπη → «αγάπε», ἡμέρα → «χεμέρα», βασιλεία → «μπασιλέια». Rescrierea e în `tts_respell()` și apare în câmpul `tts` din `tools/out/audio_list.json`. Limită: vocea nu are sunetul ü, așa că υ sună aproximativ „iu”.

---

## 5. Semnarea și publicarea APK-ului

### 5.1. Cheia de semnare

Cheia există deja: `Documents\Biblion-semnare\biblion-release.jks`, cu parola în `CITESTE-MA.txt` din același folder. Păstreaz-o **în afara repo-ului** și **salvează o copie în siguranță** (manager de parole, stick). Dacă o pierzi, nu mai poți publica actualizări care să se instaleze peste versiunea veche. Nu crea alta.

### 5.2. Build release pe PC

Fișierul `keystore.properties` din folderul proiectului (e în `.gitignore`, nu ajunge niciodată pe GitHub) spune unde e cheia și care e parola. Cu el:

```powershell
.\gradlew.bat assembleRelease
```

APK-ul semnat: `app\build\outputs\apk\release\app-release.apk` (~14 MB). De obicei nu e nevoie: GitHub îl face singur la fiecare push (vezi 5.3).

### 5.3. Release automat pe GitHub (la fiecare push)

La **fiecare push pe `main`**, GitHub Actions (`.github/workflows/release.yml`) calculează versiunea nouă, construiește APK-ul semnat și publică un Release nou (`v1.0.1`, `v1.0.2`...) cu fișierul `Biblion.apk` și lista commit-urilor noi. Nu mai schimbi nimic de mână în `app/build.gradle.kts`.

Cum crește versiunea, după mesajele commit-urilor de la release-ul trecut:

| scrii în mesajul unui commit | exemplu |
|---|---|
| nimic special | 1.4.2 → **1.4.3** |
| `[minor]` (ceva nou, mai mare) | 1.4.2 → **1.5.0** |
| `[major]` (o schimbare mare) | 1.4.2 → **2.0.0** |

**Linkul spre ultima versiune nu se schimbă niciodată** (fișierul se numește mereu `Biblion.apk`), deci îl pui o singură dată pe skipit.space:

```
https://github.com/papura-octavian/Biblion/releases/latest/download/Biblion.apk
```

Exemplu: `git commit -m "[major] Interfață nouă"`. Un push care schimbă doar fișiere `.md` (documentație) nu face release. Poți porni un release și de mână: pe GitHub, **Actions → Release APK → Run workflow**.

**Cheia de semnare** e în `Documents\Biblion-semnare\` (fișierul `biblion-release.jks` și `CITESTE-MA.txt` cu parola). Aceleași valori sunt în secretele repo-ului (`BIBLION_KEYSTORE_BASE64`, `BIBLION_KEYSTORE_PASSWORD`, `BIBLION_KEY_ALIAS`, `BIBLION_KEY_PASSWORD`) și în `keystore.properties` (în afara git-ului). **Fă-i o copie într-un loc sigur**: fără ea, aplicația nu mai poate fi actualizată peste versiunea instalată.

Ca să instalezi un release pe un telefon care are o versiune de test (construită cu Android Studio sau `installDebug`), dezinstaleaz-o întâi, o singură dată: cheile diferă. Salvează-ți progresul înainte (Setări → Backup).

---

## 6. Cum adaugi sau modifici lecții

Lecțiile sunt fișiere YAML în `content/units/` (unul pe unitate). **Nu trebuie modificat codul**: după o modificare rulezi `build_content.py` și reconstruiești APK-ul.

```yaml
id: u06
title: Declinarea a 2-a
subtitle: λόγος și ἔργον
lessons:
  - id: u06l1
    title: λόγος la singular
    theory:                      # 2-4 carduri; text Markdown simplu: **bold**, tabele cu |, sfaturi cu >
      - title: Modelul λόγος
        body: |
          | caz | formă |
          | nominativ | ὁ λόγος |
    vocab: [λόγος, θεός]          # cuvinte noi: generează automat exerciții de vocabular și le pune în recapitulare
    allow: [λόγε]                # forme de paradigmă care nu apar în NT (altfel validarea le respinge)
    exercises:
      - ending: {form: λόγου, stem: λόγ, options: [ος, ῳ, ον]}
      - parse: {form: λόγου, context: "τοῦ λόγου"}
      - sentence: {gr: "ἐν τῷ κόσμῳ ἦν", ref: jo 1:10, ro: ["era în lume"], extra: [cer]}
```

Câmpuri utile la nivel de lecție (sau de unitate, pentru toate lecțiile ei):

| câmp | rol |
|---|---|
| `rounds`, `per_round` | de câte ori se face lecția și câte exerciții are o rundă (fiecare rundă ia alte exerciții); nu se aplică parcursurilor |
| `flow: false` | lecția cu cuvinte noi nu mai e parcurs (panou pentru fiecare cuvânt, teoria printre exerciții, cuvinte vechi, propoziții compuse), ci runde ca înainte |
| `letters: [κ, λ]`, `combos: [αι]` | litere/diftongi noi: generează automat exercițiile (sunet, audio, potrivire, majuscule) |
| `practice: 10` | adaugă 10 cuvinte din NT scrise **doar cu ce s-a învățat până atunci**, cu sensul lor (citește / ascultă și alege) |
| `teaches_rough`, `teaches_iota` | de la această lecție, cuvintele de exersare pot avea spirit aspru / iota subscris |

| Tip | Ce face | „De ce?” |
|---|---|---|
| `letter`, `audio_letter`, `upper`, `match_audio` | alfabet: literă → sunet, audio → literă, majuscule | automat |
| `read`, `hear` | cum se citește un cuvânt / ascultă și alege cuvântul | automat, literă cu literă, cu regulile speciale |
| `gr_ro`, `ro_gr`, `match` | vocabular | automat |
| `article` | articolul (lema → ὁ/ἡ/τό; `{form: ...}` → articolul pe caz) | automat, din gen + tiparul terminației |
| `parse` | caz / gen / număr (`ask: case, gender, number, cgn`) | automat, din codul Nestle1904 |
| `ending` | completează terminația | automat |
| `verb` | persoana și numărul | automat; terminația e verificată față de cod |
| `type`, `listen` | tastare în greacă (tastatura din aplicație) | automat |
| `sentence` | traducere cu banca de cuvinte (`dir: ro_gr` pentru invers) | automat, cuvânt cu cuvânt din NT |
| `mc` | întrebare liberă: `{q, options, answer, why}` | scris de mână |

Orice exercițiu acceptă `why:` scris de mână. Explicațiile pentru formele din **Citire** care nu se predau în v1 sunt în `content/reader-notes.yaml`. Sensurile românești lipsă sau prea lungi se completează în `content/glosses.yaml`.

**Propoziții generate automat.** În fiecare lecție cu cuvinte noi, compilatorul face 6 propoziții scurte din cuvintele predate până atunci, de preferință cu cele noi. În lecțiile fără cuvinte noi face 3 propoziții de recapitulare. Tiparele sunt:

| tipar | exemplu |
|---|---|
| X καὶ Y | ὁ ἄρτος καὶ ὁ οἶνος → Pâinea și vinul |
| verb + complement | βλέπω τὴν θάλασσαν. → Văd marea. |
| subiect + verb + complement | ὁ ἄνθρωπος ἐσθίει τὸν ἄρτον. → Omul mănâncă pâinea. |
| subiect + verb + ἐν + loc | Πέτρος ἐστὶν ἐν τῇ οἰκίᾳ. → Petru este în casă. |

Fiecare propoziție apare pe rând în trei feluri:

- tradusă din greacă;
- tradusă în greacă, unde orice ordine a părților e corectă;
- „Ce auzi?”, construită din plăcuțe după audio.

Articolul cu substantivul formează o singură plăcuță, iar printre plăcuțe sunt și câteva în plus.

**De unde vin formele.** Formele grecești vin doar din Nestle1904, iar accentele se pun ca într-o propoziție (grav înaintea altui cuvânt, regulile encliticei ἐστιν). Formele românești („casa”, „în casă”, „pe munte”) și ce poate face fiecare cuvânt (se vede, se mănâncă, e loc...) sunt în `content/sentence-words.yaml`.

**Cum controlezi propozițiile.**

- Un cuvânt nou intră în propoziții când îl adaugi în `sentence-words.yaml`.
- Numărul de propoziții dintr-o lecție se schimbă cu `sentences: 4`.
- Le oprești cu `sentences: 0` (pe lecție) sau `sentences: false` (pe unitate).
- Codul e în `tools/sentences.py`.


---

## 7. Structura proiectului și decizii tehnice

```
app/                      aplicația Android (Kotlin + Jetpack Compose, Material 3)
  src/main/assets/        content.db + audio/ (greaca), content_he.db + audio_he/ (ebraica), Opus
  src/main/java/space/skipit/biblion/
    data/                 ContentDb (SQLite read-only), UserDb (Room), Settings (DataStore), Repository
    ui/                   ecranele: onboarding, home, lesson, review, reader, grammar, settings
    greek/                comparare greacă (tolerant/strict), sigma finală, diacritice
    hebrew/               litere și semne ebraice, forme finale, comparare (tolerant/strict)
    audio/                redare Media3 ExoPlayer din assets
content/                  lecțiile (YAML), sensuri completate, note pentru cititor
tools/                    pipeline-ul de date (Python)
tools/audio/              pipeline-ul audio (Piper / eSpeak-NG + ffmpeg)
```

- **minSdk 26 (Android 8.0)**: acoperă ~97% din telefoanele Android active; are `java.time`, iconițe adaptive și redare Opus fără biblioteci în plus. **compileSdk 37.2** (cerut de bibliotecile AndroidX actuale), targetSdk 36.
- **Conținutul** e o bază SQLite read-only construită de pipeline, nu Room `createFromAsset`: conținutul doar se citește, iar Room ar lega schema pipeline-ului Python de entitățile Kotlin (orice coloană nouă ar cere migrări). Baza se copiază din APK o dată, la prima pornire după instalare sau actualizare.
- **Progresul** (lecții, repetiție spațiată, greșeli) e în Room; **setările** în DataStore. Backup-ul automat Android e **dezactivat**, ca nimic să nu plece de pe telefon.
- **Repetiția spațiată**: Leitner cu 5 cutii, intervale 1, 2, 4, 8, 16 zile; un răspuns greșit trimite cuvântul în cutia 1.
- **Fontul** Gentium Plus (SIL, OFL) acoperă complet greaca politonică și diacriticele românești.
- **Tastatura greacă** e în aplicație. Semnele (respirații, accente, iota subscris, diereză) se pun după literă, în ordinea canonică Unicode. Verificarea ignoră implicit accentele și respirațiile; „Verificare strictă” din Setări le cere.
- **Textul NT complet** e inclus (content.db are 7,2 MB). APK-ul release are ~12 MB.

---

## 8. Probleme deschise

- **Vocea**: `joy` (CC BY-NC 4.0) la greacă și Phonikud (CC BY-NC 4.0, doar uz educațional și cercetare) la ebraică. Dacă proiectul ar deveni vreodată comercial, audio-ul trebuie regenerat cu alte voci.
- **Ebraica, de ascultat**: câteva cuvinte generate (mai ales cele terminate în ר) trebuie ascultate și, la nevoie, regenerate. În Țefania 3:14, רָנִּי se citește după regulile noastre „rani”, dar în cântare se aude „roni” (qamats qatan înaintea unui dagheș); o regulă generală ar strica alte cuvinte, așa că a rămas așa.
- **Recitire de specialitate**: explicațiile gramaticale sunt scrise cu grijă și verificate automat cu morfologia Nestle1904, dar e recomandat să le recitească, înainte de release, cineva care știe greaca biblică.
- **Date lipsă în Verset-Finder**: trei leme din vocabularul v1 nu aveau sens în română (Πέτρος G4074, Ἰωάννης G2491, Ἰουδαῖος G2453). Sunt completate în `content/glosses.yaml`. Lista actualizată apare la fiecare build în `tools/out/report.md`.
- **Mai târziu (după v1)**: export/import al progresului într-un fișier, notificare zilnică opțională, unitățile v2+ (imperfect, aorist, viitor, diateza medie/pasivă, declinarea a 3-a, participii, infinitiv, conjunctiv; texte precum 1 Ioan 1 și Marcu 1).
