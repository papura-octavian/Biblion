# Ebraica în Biblion: design

Data: 2026-12-05. Versiunea țintă pentru primul pas: **v2.0.0** (update major).

## De ce

Biblion învață acum greaca Noului Testament. Autorul vrea ca aceeași aplicație să învețe și **ebraica Vechiului Testament**, pentru oricine vrea să învețe. Cine învață o singură limbă nu trebuie să vadă nimic în plus; cine le învață pe amândouă trebuie să poată trece ușor de la una la alta.

La ebraică se adaugă ceva ce greaca nu are: **cântări din Scriptură**. Sunt cântări ebraice al căror text e exact versetul biblic (de exemplu cântările lui Barry și Batya Segal: „Hallelu et Adonai”, Psalmul 117). Cu melodie, versetul se învață mult mai ușor.

## Obiective

- Aceeași aplicație, două limbi: greacă (NT) și ebraică (VT).
- Limba se alege la prima pornire și se schimbă din titlu.
- Fiecare limbă are progresul ei, separat.
- Ebraica pornește de la zero: alfabetul (22 de litere și 5 forme finale), vocalele (niqqud), dagheșul și șva, până la citirea cu voce a Genezei 1:1.
- Citire: tot VT în ebraică, cu traducerea Cornilescu alături.
- O secțiune „Cântări din Scriptură”: textul biblic al cântării, rând cu rând, cu sensul fiecărui cuvânt și o lecție scurtă. Melodia se ascultă pe YouTube.
- După v2.0.0: unități ebraice pe teme, câteva la fiecare release, cu aceleași reguli ca la greacă.

## Ce nu intră (non-obiective)

- Aramaica (părți din Daniel și Ezra): apare în Citire așa cum e în text, dar nu se predă.
- Accentele de cântare (te'amim) nu se arată și nu se predau.
- Înregistrările cântărilor nu se pun în aplicație (au drepturi de autor). Asta se poate schimba doar cu acordul scris al autorilor, pe care îl cere autorul aplicației.
- Unitățile ebraice pe teme nu intră în v2.0.0.

## Ce ar face proiectul un eșec, chiar dacă merge tehnic (anti-obiective)

- **Umplutură („slop”).** Fără texte de umplutură, emoji, explicații lungi în meniuri, decorațiuni sau ecrane în plus. Setările rămân scurte. Fiecare ecran ebraic urmează stilul aplicației: negru și alb, fără culori de accent.
- Ebraică afișată greșit: vocale lipsă sau mutate, rânduri de la dreapta la stânga stricate, cuvinte rupte, font fără niqqud.
- Orice regres la cursul de greacă: alt conținut, progres pierdut, audio schimbat.
- Gamificare: fără XP, serii sau recompense, ca la greacă.
- Folosirea internetului de către aplicație, în afară de verificarea actualizărilor.

## Constrângeri

- **Internet:** permisiunea INTERNET servește doar verificarea actualizărilor și descărcarea APK-ului. Linkul YouTube al unei cântări se deschide **în afara aplicației**, cu un Intent către YouTube sau browser; aplicația nu încarcă nimic singură. Autorul a aprobat asta.
- **Date:** din Verset-Finder (doar citire, ca la greacă):
  - `original.json`: VT ebraic WLC 4.20, cu vocale, fără te'amim, versificare deja mapată la KJV;
  - `original-words.json`: lema Strong (H…) și morfologia OSHB pentru fiecare cuvânt;
  - `lexicon.json`: 9.204 leme ebraice cu transliterare, sens în română și explicație;
  - `rccv.json`: Cornilescu pentru VT.

  Licențe: WLC e domeniu public; lemele și morfologia OSHB sunt CC BY 4.0, iar lexiconul ebraic vine din STEPBible TBESH (CC BY 4.0). Toate se atribuie în Despre/Licențe.

  Acoperire: 640 de leme (circa 4% din cuvintele textului) n-au sens în română, iar doar 304 au explicație, cam ca la greacă. Lecțiile și cântările folosesc doar leme cu sens în română (validarea o cere); lipsurile se completează în `content/he/glosses.yaml`.
- **Voce:** Piper nu are o voce ebraică oficială. Candidatul e o voce Piper ebraică bazată pe Phonikud (text cu vocale → foneme cu accent). Licența e necomercială, compatibilă cu Biblion (gratuit), la fel ca vocea „joy”. Constructorul verifică modelul exact și licența lui înainte de folosire și le trece în Licențe. Verificarea cu Whisper merge și pe ebraică.
- **Font:** un font ebraic serif cu niqqud complet și licență liberă, de pildă **Ezra SIL** (SIL OFL 1.1), făcut pentru textul biblic. Alternativa e Noto Serif Hebrew (OFL).
- **Regulile cursului, ca la greacă:**
  - niciun cuvânt nepredat în exerciții;
  - capcanele diferă doar prin litere;
  - lecțiile au multe repetiții;
  - lecțiile nu sunt blocate;
  - sensul e lângă fiecare cuvânt;
  - sunetele de răspuns sunt aceleași.
- **Release:** fiecare push pe `main` face un release. Pentru v2.0.0, mesajul commit-ului conține `[major]`. Subiectele commit-urilor sunt în română, cu diacritice, pentru că apar în „Ce e nou”.

## Abordări luate în calcul

1. **Un singur conținut pentru ambele limbi**, cu eticheta limbii pe fiecare lecție, cuvânt și verset. Pare simplu, dar fiecare schimbare la ebraică atinge codul grecii și riscul de regres crește. *Respinsă.*
2. **Două conținuturi separate în aceeași aplicație.** Greaca rămâne neatinsă. Ebraica are baza ei de date, audio-ul ei și fișierele ei de conținut. Aplicația o deschide pe cea a limbii alese; progresul stă în aceeași bază a utilizatorului, separat prin id-uri. *Aleasă*, pentru siguranța grecii și pentru că ebraica poate crește pas cu pas.
3. **O aplicație separată pentru ebraică.** Autorul a spus explicit „tot în aceeași aplicație”. *Respinsă.*

Alegerea între 1 și 2 a fost a constructorului (autorul nu scrie cod); autorul a aprobat-o.

## Ce s-a hotărât

### Alegerea limbii (varianta A din machete)

- **Prima pornire:** ecranul „Ce vrei să înveți?” are două carduri:
  - „Greaca · Noul Testament”, cu un rând de text grecesc (Ἐν ἀρχῇ ἦν ὁ λόγος);
  - „Ebraica · Vechiul Testament”, cu un rând de text ebraic (בְּרֵאשִׁית בָּרָא אֱלֹהִים).

  Sub carduri scrie, mic: „Poți schimba oricând, de pe titlu.” Urmează întrebarea de nivel a limbii alese, „De unde începi?”, ca acum la greacă. Ebraica are variante proprii, de exemplu „Sunt începător” și „Știu deja alfabetul”.
- **Titlul** de pe Acasă e cuvântul „carte” în limba aleasă: **Βιβλίον** sau **סֵפֶר**, urmat de un semn mic ⌄. Apăsat, deschide o foaie de jos „Ce înveți” cu cele două limbi. Fiecare rând arată unde ai rămas (unitatea sau lecția) și cuvântul-titlu al limbii; limba curentă e bifată.
- **Utilizatorii existenți** (au deja un nivel ales) nu văd ecranul de alegere: rămân pe greacă, cu tot progresul. Ebraica o găsesc din titlu. Prima deschidere a ebraicii pune întrebarea de nivel pentru ebraică.
- În limba aleasă, totul e în limba aceea: Acasă (Continuă, versetul zilei, Exersează), Învață, Citire, Gramatică, cartonașele, recapitularea, greșelile și jocurile.

### Pronunția ebraică

Autorul vrea pronunția folosită la ITP București. Nu se găsește public: ebraica de acolo o predă decanul Romulus Ganea, după manualul lui (*Limba Ebraică*, By Horeb, 2009). **Provizoriu: pronunția israeliană modernă.** E cea uzuală în seminarii, e cea a cântărilor (Barry și Batya Segal cântă așa) și e cea pe care o știe vocea. Autorul confirmă sau corectează înainte de generarea audio-ului; asta nu blochează restul.

Reguli de pornire, de verificat:
- ח, כ fără dagheș: „h”;
- ע, א: nu se aud;
- ו: „v”;
- ת: „t”;
- ש: „ș”;
- צ: „ț”;
- qamaț: „a” (qamaț qatan: „o”);
- יְהוָה se citește „Adonai”, ca în tradiție și în cântări.

Transliterarea afișată folosește litere românești: „bereșit bara Elohim”.

### Cântări din Scriptură

- **Locul:** în ebraică, ecranul Citire începe cu o bandă orizontală „Cântări din Scriptură”, iar sub ea vin cărțile VT. Fiecare card arată începutul în ebraică, titlul în română și referința.
- **Pagina cântării:**
  - titlul, referința și butonul „▶ Ascultă cântarea”, care deschide linkul YouTube oficial în afara aplicației;
  - textul pe rânduri, în ordinea cântării: ebraica cu vocale, cum se citește și traducerea Cornilescu a rândului;
  - fiecare cuvânt se poate apăsa și arată sensul, ca în Citire;
  - jos, butonul „Învață versurile” pornește o lecție generată din cântare, care predă cuvintele cântării, deci nu încalcă regula „niciun cuvânt nepredat”.
- **Lista de cântări o alege autorul, manual.** În v2.0.0 intră doar două:
  - **„Hallelu Et Adonai”**: Psalmul 117:1–2;
  - **„Rejoice, Daughter of Zion”**: Țefania 3:14–17;

  ambele de Barry și Batya Segal. Altele se adaugă când le dă autorul. Pentru fiecare cântare:
  - **Structura o dă autorul**, cu versurile cântate (fără vocale), împărțite în refren și strofe, cu ×2 la repetiții. Le-a dat deja pentru ambele cântări.
  - **Pagina cântării urmează cântarea:** titlurile „Refren”, „Strofa 1”… și „×2” la repetiții. Refrenul se scrie complet prima dată, iar mai jos apare doar „Refren”, ca să nu se repete textul.
  - **Fiecare rând e făcut din cuvinte ale pasajului biblic (WLC, cu vocale)**, în ordinea în care se cântă. Cântarea poate sări cuvinte sau poate lua un cuvânt din alt verset al aceluiași pasaj; nimic nu se inventează. De exemplu, la Țefania 3:15, cântarea are אַל־תִּירָאִי din 3:16 în loc de „לֹא־תִירְאִי רָע עוֹד”. La 3:17, sare peste „יַחֲרִישׁ בְּאַהֲבָתוֹ”.
  - Fiecare cuvânt păstrează lema și sensul, deci se poate apăsa. Versetul întreg rămâne în Citire.
  - **ה׳ din versuri e יְהוָה**, citit „Adonai”.
  - **Formatul** în `content/he/songs.yaml`: fiecare rând = listă de cuvinte date prin verset și poziția cuvântului în verset. Validarea verifică că fiecare cuvânt al rândului, fără vocale, e cel din versurile autorului.
  - Linkul YouTube e de pe canalul oficial al artistului; fără link oficial, cântarea intră fără buton.

  Cântările cu text din Noul Testament în ebraică nu intră deocamdată.
- **Datele** stau în `content/he/songs.yaml`:
  - `id`, `title` (română), `ref`, `youtube` (opțional);
  - `lines`: fiecare rând = interval de cuvinte dintr-un verset.

### Foaia unui cuvânt (Citire și cântări) — decizia constructorului

E aceeași foaie ca la greacă:
- cuvântul;
- cum se citește și audio;
- lema, sensul și explicația, când există;
- analiza gramaticală în română.

În plus față de greacă, **prefixele se despart**: ב, כ, ל, ו, ה, מ, ש. Fiecare parte își are sensul ei, de exemplu בְּרֵאשִׁית = בְּ „în” + רֵאשִׁית „început”. Codurile OSHB (de exemplu `HC/Td/Ncbsa`) se traduc în română cu un modul nou, ca `morph.py`.

Termenii sunt cei obișnuiți în manualele românești de ebraică biblică:
- perfect și imperfect;
- numele temelor verbale (Qal, Nifal, Piel, Pual, Hifil, Hofal, Hitpael);
- starea construită.

Dacă autorul află alți termeni de la ITP, se schimbă doar tabelul de traduceri.

### Vocalele în capcane — decizia constructorului

Regula autorului e ca variantele greșite să difere prin litere, nu prin locul accentului. Motivul: exercițiul trebuie să verifice ce citești și ce auzi.

În ebraică, vocalele (niqqud), dagheșul și punctul lui ש/שׂ **schimbă sunetul**, deci contează ca litere. Lecțiile de vocale pot avea, de exemplu, „Ce auzi?” cu בָּ / בִּ / בֻּ sau cu בּ / ב.

Semnele care nu schimbă sunetul (meteg, maqaf) nu fac diferența între variante.

La scris, modul obișnuit compară doar consoanele (vocalele se scriu greu pe telefon); modul strict cere și vocalele.

## Cum se construiește (în mare)

- **Conținut separat:**
  - `content/he/` (unități, glose, versetele zilei, cântări) → `app/src/main/assets/content_he.db`;
  - audio în `assets/audio_he/`;
  - greaca rămâne în `content/`, `content.db` și `assets/audio/`, neschimbată.
- **Construire:** același mod de lucru ca la greacă (YAML → SQLite, validare strictă, listă audio, raport). Partea specifică limbii trece printr-un modul `hebrew.py` cu aceleași funcții ca `greek.py`: fără semne, pronunție, rescriere pentru voce, împărțire în cuvinte, capcane pe litere. Capcanele folosesc perechi de litere care se confundă: ב/כ/פ, ד/ר, ה/ח/ת, ו/ז/ן, ס/ם, ע/צ, ט/מ.
- **Aplicația:**
  - `ContentDb` primește numele asset-ului;
  - un `Repository` per limbă; la schimbarea limbii se folosește celălalt;
  - setarea `language` (implicit greacă pentru instalările vechi);
  - nivelul, recordul la jocuri și locul „Continuă” se țin pe limbă;
  - progresul și cartonașele stau în aceeași `UserDb`: id-urile lecțiilor ebraice au prefix propriu (de exemplu `h01l01`), iar cheile cuvintelor sunt deja diferite (G… / H…);
  - exportul și importul progresului includ ambele limbi.
- **Text ebraic:** blocurile ebraice se afișează de la dreapta la stânga, aliniate la dreapta, cu fontul ebraic. Mărimea textului din Setări se aplică și aici. Tabelele din teorie suportă celule ebraice.
- **Scris:** la exercițiile de scris, o tastatură ebraică în aplicație, ca tastatura greacă: 22 de litere, formele finale puse automat, vocale pe un rând separat. În modul obișnuit se compară doar literele; modul „strict” din Setări cere și vocalele.

## Ce intră în v2.0.0

1. Alegerea limbii (prima pornire, titlul, foaia „Ce înveți”), cu greaca neschimbată.
2. Blocul de citire ebraică:
   - alfabetul (22 de litere, 5 forme finale);
   - vocalele;
   - dagheșul și șva;
   - primele cuvinte citite;
   - Geneza 1:1, cu audio, repetiții și exerciții de citire, ascultare și alegere.
3. Citire VT: ebraică și Cornilescu, apeși un cuvânt și vezi lema, sensul și explicația.
4. Versetul zilei din VT.
5. Cântări din Scriptură: Psalmul 117 și Țefania 3:14–17, fiecare cu „Învață versurile”.
6. Gramatica (tabelele din lecțiile ebraice), cartonașele, recapitularea, greșelile și jocurile, pe cuvintele ebraice învățate.
7. Licențe actualizate: WLC, OSHB (CC BY 4.0), STEPBible TBESH (CC BY 4.0), vocea ebraică și fontul ebraic.

## Lăsat constructorului

- Numele exacte ale fișierelor, tabelelor și claselor; cât cod din `lessons.py` se împarte între limbi.
- Ordinea literelor și a vocalelor în lecții (ca să se poată citi cuvinte reale cât mai devreme) și câte lecții are blocul de citire.
- Alegerea finală a fontului și a modelului de voce, după verificarea licențelor și a calității pe telefon.
- Textele exacte din ecrane, scurte și în stilul aplicației.

## Rămâne deschis (îl hotărăște autorul)

- Confirmarea pronunției de la ITP: înainte de generarea audio-ului ebraic.
- Cântările de după v2.0.0: le dă autorul, una câte una.
