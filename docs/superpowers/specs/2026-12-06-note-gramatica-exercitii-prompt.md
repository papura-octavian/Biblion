# Project: Biblion 2.1: teste cu notă, ghid de gramatică, exerciții noi

## Overview
Biblion (Android, Kotlin/Compose, offline) învață vorbitorii de română greaca NT și ebraica VT. Versiunea 2.1 face trei lucruri, în **ambele limbi**: testele dau o notă, Gramatica explică cazurile / timpurile verbale cu tabele, iar cursul primește exerciții și unități noi.

## Goals
- Cine dă un test vede **cât știe** (o notă), nu doar „trecut / picat”.
- Cine nu știe bine ce e un caz sau un timp verbal îl înțelege din aplicație, pe scurt, cu exemple din română.
- Cursul continuă: mai mult de exersat și materie nouă, fără cuvinte nepredate.

## Core Features
1. **Testele cu notă** (greacă și ebraică)
   - La final: nota pe scara românească 1–10 (procentul × 10, rotunjit la jumătate de punct, minimum 1), „X din Y corecte” și pe ce părți ai greșit (citire, sens, ascultare, scriere, gramatică, după tipul exercițiului).
   - Se poate pica, dar nota **nu afectează nimic**: testul terminat contează ca făcut, orice notă ai avea; drumul „Continuă” merge mai departe. Nu mai există „Test trecut / Mai încearcă”.
   - Greșelile intră ca până acum în „Greșelile mele”.
   - Pe rândul testului din Învață apare ultima notă (informativ).
2. **Ghidul de gramatică** (sus în ecranul Gramatică, pe limbă)
   - Articole scurte, scrise pentru cine n-a mai făcut gramatică, cu comparații din română.
   - Greacă: ce e un caz și fiecare caz (cu româna alături), articolul, declinările 1–3, adjectivul, pronumele personale; ce sunt timpul, aspectul, modul și diateza; prezentul, imperfectul, viitorul, aoristul, perfectul; εἰμί. Tabele de declinare și conjugare.
   - Ebraică: de ce ebraica nu are cazuri și cum spune aceleași lucruri (ordinea cuvintelor, prepozițiile, אֶת, starea construită); genul și numărul; articolul; prepozițiile lipite; sufixele posesive; verbul: rădăcina, perfectul și imperfectul qal, vav consecutiv; binyanim pe scurt. Tabele.
   - Conținutul stă în YAML (`content/grammar.yaml`, `content/he/grammar.yaml`), compilat în baza de date și validat: fiecare cuvânt grecesc / ebraic din tabele există în text sau în lexicon (sau e declarat explicit).
3. **Exerciții și unități noi** (cât mai multe, în ordinea asta)
   - Ebraică: unități noi după citire (articolul și prepozițiile; genul, numărul și starea construită; verbul qal), cu texte scurte (de ex. Psalmul 23:1, Geneza 1:1–5).
   - Greacă: unitatea următoare din „mai târziu” (imperfectul / aoristul), cu propoziții din cuvintele predate.
   - Mai multe exerciții de exersare în lecțiile existente unde rundele se repetă prea mult.

## Tech / Platform
- Android (minSdk 26), Kotlin + Jetpack Compose; conținut în SQLite read-only (`content.db`, `content_he.db`) construit de pipeline-ul Python (`tools/build_content.py`, `tools/build_hebrew.py`).
- Audio generat local (Piper: „joy” pentru greacă, Phonikud pentru ebraică), pentru orice cuvânt nou din exerciții.
- Commit-uri pe ramura `ebraica`; release: merge în `main` cu `[minor]` (→ 2.1.0) și push. Autorul a aprobat release-ul direct, fără altă confirmare.

## Data
- Nota testului: în progresul din Room (ultima notă pe test), fără migrare care să piardă progresul existent.
- Ghidul: tabel nou în baza de conținut (titlu, ordine, text markdown).

## Constraints & Non-Goals
- Fără gamificare (fără XP nou, serii, clasamente); nota e informativă.
- Niciun cuvânt nepredat în exerciții; capcanele diferă doar prin litere.
- Româna cu diacritice în interfață și conținut; comentariile din cod fără diacritice.
- Greaca existentă rămâne neschimbată, în afară de testele cu notă și ce se adaugă.
- Fără rețea nouă; totul offline.
- Fără întrebări către autor până la final: deciziile se notează și se raportează.

## Success Criteria
- Un test terminat arată nota, „X din Y” și părțile slabe, în ambele limbi; un test cu notă mică nu blochează nimic.
- Gramatica are ghidul, cu tabele, în ambele limbi; validarea trece.
- Unitățile noi se construiesc fără erori, cu audio complet („lipsă: 0”).
- Testele Python și Kotlin trec; release-ul 2.1.0 apare pe GitHub.

## Open Questions / Assumptions
- Scara 1–10 și rotunjirea la 0,5 sunt alegerea mea (școala românească).
- Testul terminat contează ca făcut indiferent de notă (interpretarea lui „nu afectează cu nimic”).
- Câte unități noi intră în 2.1 depinde de cât se poate valida bine; restul rămâne pentru 2.2.
