# typst-4225 results, run 20261206-0450-62e151fde

Lines copied exactly, out of the lines in the case. `main` → `patch` (cluster kept in one text item).
Preview and pypdf read only ToUnicode; `+rewrite` (Thai only) adds the krilla ToUnicode fix on top.

| Case | Reported in | Font | Preview | pdf.js | PDFium | poppler | poppler-raw | MuPDF | pypdf | pdfminer |
|---|---|---|---|---|---|---|---|---|---|---|
| 4225-op-devanagari | typst#4225 OP (Siddhanta not free; Noto Sans Devanagari) | Noto Sans Devanagari | 0 → 0 of 2 | 0 → 0 of 2 | 1 → 1 of 2 | 0 → 1 of 2 | 1 → 1 of 2 | 1 → 2 of 2 | 0 → 0 of 2 | 0 → 0 of 2 |
| 4225-amiri | typst#4225 Waelwindows | Amiri | 1 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 1 → 1 of 1 | 0 → 0 of 1 | 1 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 4225-scheherazade | typst#4225 Waelwindows | Scheherazade New | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 1 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 4225-bengali-ua1 | typst#4225 EdgeGreg | Noto Sans Bengali (ua-1) | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 4225-naskh-ua1 | typst#4225 EdgeGreg | Noto Naskh Arabic (ua-1) | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 4225-nastaliq-ua1 | typst#4225 EdgeGreg | Noto Nastaliq Urdu (ua-1) | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 4225-persian-ua1 | typst#4225 EdgeGreg | Noto Naskh Arabic (ua-1) | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 4225-plex-arabic-a2a | typst#4225 haazeem | IBM Plex Sans Arabic (a-2a) | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 4225-khmer | typst#4225 / krilla#425 Sovichea | Noto Sans Khmer | 0 → 0 of 2 | 0 → 0 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 1 of 2 | 0 → 0 of 2 | 0 → 0 of 2 |
| 8767-din91379 | typst#8767 vk-github18 | default | 0 → 0 of 6 | 0 → 0 of 6 | 0 → 1 of 6 | 0 → 6 of 6 | 0 → 3 of 6 | 0 → 6 of 6 | 0 → 0 of 6 | 0 → 0 of 6 |
| 8767-monegasque | typst#8767 jeanm | default | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 7610-thai-notosans | typst#7610 FUNCTIAL | Noto Sans Thai | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 7610-thai-notosans +rewrite | typst#7610 FUNCTIAL | Noto Sans Thai | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 0 of 1 |
| 7610-thai-sarabun | typst#7610 FUNCTIAL | Sarabun | 0 → 0 of 1 | 0 → 0 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 0 of 1 | 0 → 0 of 1 |
| 7610-thai-sarabun +rewrite | typst#7610 FUNCTIAL | Sarabun | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 1 of 1 | 0 → 0 of 1 |
| 411-megacare-niramit | krilla#411 megacare-dev | Niramit | 0 → 1 of 2 | 0 → 0 of 2 | 1 → 2 of 2 | 1 → 2 of 2 | 1 → 2 of 2 | 0 → 2 of 2 | 0 → 0 of 2 | 0 → 0 of 2 |
| 411-megacare-niramit +rewrite | krilla#411 megacare-dev | Niramit | 2 → 2 of 2 | 1 → 2 of 2 | 1 → 2 of 2 | 1 → 2 of 2 | 1 → 2 of 2 | 1 → 2 of 2 | 2 → 2 of 2 | 0 → 0 of 2 |
| 411-megacare-sarabun | krilla#411 megacare-dev | Sarabun | 0 → 1 of 2 | 0 → 0 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 0 of 2 | 0 → 0 of 2 |
| 411-megacare-sarabun +rewrite | krilla#411 megacare-dev | Sarabun | 2 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 2 → 2 of 2 | 0 → 0 of 2 |
| 411-megacare-notosans | krilla#411 megacare-dev | Noto Sans Thai | 0 → 1 of 2 | 0 → 0 of 2 | 0 → 0 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 0 of 2 | 0 → 0 of 2 |
| 411-megacare-notosans +rewrite | krilla#411 megacare-dev | Noto Sans Thai | 2 → 2 of 2 | 1 → 2 of 2 | 0 → 0 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 2 → 2 of 2 | 0 → 0 of 2 |
| 411-megacare-sarabun-ua1 | krilla#411 megacare-dev | Sarabun (ua-1) | 0 → 0 of 2 | 0 → 0 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 1 of 2 | 0 → 0 of 2 | 0 → 0 of 2 |
| 411-megacare-sarabun-ua1 +rewrite | krilla#411 megacare-dev | Sarabun (ua-1) | 2 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 0 → 2 of 2 | 2 → 2 of 2 | 0 → 0 of 2 |

What each reader copied is in results.json (`got`).
