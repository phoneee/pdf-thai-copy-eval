# typst-thai-fix results, run 20261217-0630-b931fdd6a

Run `20261217-0630-b931fdd6a` (2026-12-17T06:30:14+00:00), harness commit `b931fdd6a`, macOS 27.2.1 arm64.

| | name | version |
|---|---|---|
| reader | PDFKit (Preview) | macOS 27.2.1 |
| reader | pdf.js (Firefox) | 6.5.438 |
| reader | PDFium (Chrome) | pypdfium2 5.15.1 |
| reader | poppler | pdftotext version 26.11.0 |
| reader | MuPDF | 1.28.6 (PyMuPDF 2.1) |
| reader | Ghostscript | 10.08.0 |
| reader | pypdf | 7.0.0 |
| reader | pdfminer.six | 20260107 |
| build | typst-1af45c6 | typst/typst@1af45c679 |
| build | typst-thai | typst/typst@1af45c679 + tools/typst/thai-fixes.patch |
| build | typst-thai-krilla | typst/typst@1af45c679 + tools/typst/thai-fixes.patch, krilla@09cd8eb1c + tools/krilla/perglyph-typst-pin.patch |
| build | typst-thai-nospan | typst/typst@1af45c679 + tools/typst/thai-fixes.patch, krilla@09cd8eb1c + tools/krilla/perglyph-nospan-typst-pin.patch |
| tool | typst (installed) | typst 0.15.1 (unknown commit) |
| tool | LibreOffice | LibreOffice 26.8.3.1 861effc5289d539f15c4c18d1ba8579ffd78728b |
| tool | Chrome | Google Chrome 159.0.8154.59 |
| tool | XeTeX | XeTeX 3.141592653-2.6-0.999998 (TeX Live 2026) |
| tool | LuaHBTeX | This is LuaHBTeX, Version 1.24.0 (TeX Live 2026) |
| tool | veraPDF | veraPDF 1.30.0 |

## 1. Wikipedia lines copied exactly

Two numbers: exact / with SARA AM copied as nikhahit + SARA AA counted as equal.

### Thai, 120 lines x 5 fonts

| reader | main | typst | both | nospan |
|---|---|---|---|---|
| PDFKit | 1% | 1% | 74% / 98% | 74% / 98% |
| pdf.js | 0% | 0% | 76% / 99% | 76% / 99% |
| PDFium | 81% | 91% | 91% | 86% |
| poppler | 76% | 90% | 90% | 78% |
| MuPDF | 58% | 100% | 100% | 100% |
| Ghostscript | 0% | 0% | 45% / 56% | 45% / 57% |
| pdfminer | 0% | 0% | 27% / 32% | 27% / 32% |
| pypdf | 0% | 0% | 75% / 99% | 75% / 99% |

Failing lines per font, PDFium and poppler (both fixes):

- PDFium: NotoSansThai 38, THSarabunNew 3, Kinnari 2, Niramit 4, Sarabun 2
- poppler: NotoSansThai 2, THSarabunNew 0, Kinnari 40, Niramit 11, Sarabun 2
- MuPDF: NotoSansThai 0, THSarabunNew 0, Kinnari 0, Niramit 0, Sarabun 0

### Lao, 35 lines x 2 fonts

| reader | main | typst | both | nospan |
|---|---|---|---|---|
| PDFKit | 2% | 2% | 40% | 40% |
| pdf.js | 0% | 0% | 72% / 82% | 72% / 84% |
| PDFium | 68% | 70% | 70% | 51% |
| poppler | 51% | 51% | 51% | 61% |
| MuPDF | 71% / 72% | 97% / 100% | 92% / 95% | 92% / 95% |
| Ghostscript | 0% | 0% | 32% / 38% | 32% / 38% |
| pdfminer | 0% | 0% | 28% / 34% | 28% / 34% |
| pypdf | 0% | 0% | 32% / 38% | 32% / 38% |

Failing lines per font, PDFium and poppler (both fixes):

- PDFium: NotoSansLao 21, LaoSangamMN 0
- poppler: NotoSansLao 34, LaoSangamMN 0
- MuPDF: NotoSansLao 0, LaoSangamMN 3

## 2. Short cases

✓ = copied exactly (SARA AM as nikhahit + SARA AA counts).

### `doubled`: tone mark split into its own text item (typst#4225) (Sarabun)

Source: `กซึ่งก กขึ้นก กสิ่งก กครั้งก / กั้น ครั้ง ซึ่ง น้ำ`

| build | PDFKit | pdf.js | PDFium | poppler | MuPDF | Ghostscript | pdfminer | pypdf |
|---|---|---|---|---|---|---|---|---|
| main | `กซึ่ซึ่งก กขึ้ขึ้นก กสิ่ซึ่งก กครั้ขึ้งก กขึ้น ครั้ขึ้ง ซึ่ซึ่ง น` | `กซึ่ซึ่งก กขึ้ขึ้นก กสิ่ซึ่งก กครั้ขึ้งก กขึ้น ครั้ขึ้ง ซึ่ซึ่ง น` | `กซึ่ซึ่งก กขึ้ขึ้นก กสิ่สิ่งก กครั้รั้งก กั้กั้น ครั้รั้ง ซึ่ซึ่ง น้ำ` | `กซึ่ซึ่งก กขึ้ขึ้นก กสิ่สิ่งก กครั้รั้งก กั้กั้น ครั้รั้ง ซึ่ซึ่ง น้ำ` | `กซึ่ซึ่งก กขึ้ขึ้นก กสิ่สิ่่งก กครั้รั้้งก กั้กั้้น ครั้รั้้ง ซึ่ซึ่ง น้ำ` | `กึ᱓งก กึ᱋นก กิᱲ งก กคัᱬงก ึ᱓ ึ᱋ ึ᱋ ึ᱓ กน คัᱬง ึ᱓ง น ึ᱓ ึ᱋ึ᱋` | `กซึ่(cid:3) ซึ่งก กขึ้(cid:3) ขึ้นก กสิ่(cid:11) ซึ่งก กครั้(cid:14) ขึ้งก ก(cid:14) ขึ้น ครั้(cid:14) ขึ้ง ซึ่(cid:3) ซึ่ง น(cid:15)(cid:16)` | `กซึ่ซึ่งก กขึ้ขึ้นก กสิ่ ซึ่งก กครั้ขึ้งก กขึ้น ครั้ขึ้ง ซึ่ซึ่ง น` |
| typst | `กซึ่งก กขึ้นก กสิ่งก กครั้งก กน ครั้ง ซึ่ง น` | `กซึ่งก กขึ้นก กสิ่งก กครั้งก กน ครั้ง ซึ่ง น` | ✓ | ✓ | ✓ | `กึ᱓งก กึ᱋นก กิᱲ งก กคัᱬงก     กน คัᱬง ึ᱓ง น   ` | `กซึ่(cid:3) (cid:4)งก กขึ้(cid:3) (cid:8)นก กสิ่(cid:11) (cid:4)งก กครั้(cid:14) (cid:8)งก ก(cid:14) (cid:8)น ครั้(cid:14) (cid:8)ง ซึ่(cid:3) (cid:4)ง น(cid:15)(cid:16)` | `กซึ่งก กขึ้นก กสิ่ งก กครั้งก กน ครั้ง ซึ่ง น` |
| both | ✓ | ✓ | ✓ | ✓ | ✓ | `กซึงก กขึนก กสิงก กครังก ่ ้ ้ ่ กัน ครัง ซึง นํ้า ่ ้ ้` | `กซึ ่งก กขึ ้นก กสิ ่งก กครั ้งก กั ้น ครั ้ง ซึ ่ง นํ้า` | ✓ |
| nospan | ✓ | ✓ | ✓ | ✓ | ✓ | `กซึงก กขึนก กสิงก กครังก ่ ้ ้ ่ กัน ครัง ซึง นํ้า ่ ้ ้` | `กซึ ่งก กขึ ้นก กสิ ่งก กครั ้งก กั ้น ครั ้ง ซึ ่ง นํ้า` | ✓ |

### `raised`: GPOS-raised mark in a text object of its own inside the /ActualText span (NotoSansThai)

Source: `ทั้งสิ้น เอเชียตะวันตก`

| build | PDFKit | pdf.js | PDFium | poppler | MuPDF | Ghostscript | pdfminer | pypdf |
|---|---|---|---|---|---|---|---|---|
| main | `ทั้ทั้งสิ้ทั้น เอเชีชียตะวันตก` | `ทั้ทั้งสิ้ทั้น เอเชีชียตะวันตก` | `ทั้งทั้ สิ้น เอเชี สิ้ ยตะ ชี วันตก` | `ทั้ง ทั้ สิ้น สิ้ เอเชีชียตะวันตก` | `ทั้ทั้งสิ้สิ้้น เอเชีชียตะวันตก` | `ัᱠงิᱳน เ อเชียตะวันตก ชี ัᱠ ัᱠ` | `ทั้(cid:2) ทั้งสิ้(cid:6) ทั้น เอเชีชียตะวั(cid:2)นตก` | `ทั้ทั้งสิ้ทั้น เอเชีชียตะวันตก` |
| typst | ✓ | `ทั้งสิ้น เอเชียตะวันตก` | `ทั้งทั้ สิ้น เอเ สิ้ ชียตะ ชี วันตก` | ✓ | ✓ | `ัᱠงิᱳน เ อเชียตะวันตก  ` | `ทั้(cid:2) (cid:3)งสิ้(cid:6) (cid:3)น เอเชี(cid:12)ยตะวั(cid:2)นตก` | `ทั้งสิ้น เอเชี ยตะวันตก` |
| both | ✓ | ✓ | `ทั้งทั้ สิ้น เอเ สิ้ ชียตะ ชี วันตก` | ✓ | ✓ | `ทังสน เิ อเชยตะวนตกั ี ้ ้` | `ทั ้งสิ ้น เอเชียตะวันตก` | ✓ |
| nospan | ✓ | ✓ | `ทั้งทั้ สิ้น เอเ สิ้ ชียตะวันตก ชี` | ✓ | ✓ | `ทังสน เิ อเชยตะวนตกั ี ้ ้` | `ทั ้งสิ ้น เอเชียตะวันตก` | ✓ |

### `space`: space after an /ActualText span that ends with a mark (NotoSansThai)

Source: `สิทธิ์ มีความ ธิ มี ก มี`

| build | PDFKit | pdf.js | PDFium | poppler | MuPDF | Ghostscript | pdfminer | pypdf |
|---|---|---|---|---|---|---|---|---|
| main | `สิทธิ์ธิ์ มีความ ธิ์ มี ก มี` | `สิทธิ์ธิ์ มีความี ธิ์ มี ก มี` | `สิทธิ์ธิ์มีความ ธิมี ก มี` | `สิทธิ์ธิ์ มีความ ธิ มี ก มี` | `สิทธิ์ธิ์ มีความ ธิ มี ก มี` | `สิท ิᱤ  มีควา มี ิᱤ  มี ก  มี ิᱤ` | `สิ(cid:2)ทธิ์(cid:2) ธิ์ มี(cid:8)ความี ธิ์(cid:2) มี(cid:8) ก มี(cid:8)` | `สิทธิ์ธิ์ มีความี ธิ์ มี ก มี` |
| typst | `สิทธิ์ มีความ ธิ์ มี ก มี` | `สิทธิ์ มีความี ธิ์ มี ก มี` | `สิทธิ์มีความ ธิมี ก มี` | ✓ | ✓ | `สิท ิᱤ  มีควา มี ิᱤ  มี ก  มี ` | `สิ(cid:2)ทธิ์(cid:2) (cid:5) มี(cid:8)ความี ธิ์(cid:2) มี(cid:8) ก มี(cid:8)` | `สิทธิ์ มีความี ธิ์ มี ก มี` |
| both | ✓ | ✓ | `สิทธิ์มีความ ธิมี ก มี` | ✓ | ✓ | `สทิ ธ ิ มความ ี ธ ิ ม ก ี มี ์` | `สิทธิ ์ มีความ ธิ มี ก มี` | ✓ |
| nospan | ✓ | ✓ | `สิทธิ์ มีความ ธิ มี ก มี ธิ์` | ✓ | ✓ | `สทิ ธ มิ ความ ธี มิ ก มี ี ์` | `สิทธิ ์ มีความ ธิ มี ก มี` | ✓ |

### `shifted`: mark shifted left over a tall consonant (Kinnari)

Source: `เป็น ฝั่ง พื้นที่`

| build | PDFKit | pdf.js | PDFium | poppler | MuPDF | Ghostscript | pdfminer | pypdf |
|---|---|---|---|---|---|---|---|---|
| main | ✓ | `เป็น ฝั่ง พื้นที่` | `เป็น ฝั่ง พื้ นที่` | `เป็ น ฝั่ ง พื้ นที่` | ✓ | `เป็ น ัᱥ ง ืᱧ นีᱟ` | `เป็(cid:3) น ฝั่(cid:7) (cid:8) ง พื้(cid:11) (cid:12) นที่(cid:14) (cid:8)` | `เป็น ฝั่ง พื้ นที่` |
| typst | ✓ | `เป็น ฝั่ง พื้นที่` | `เป็น ฝั่ง พื้ นที่` | `เป็ น ฝั่ ง พื้ นที่` | ✓ | `เป็ น ัᱥ ง ืᱧ นีᱟ` | `เป็(cid:3) น ฝั่(cid:7) (cid:8) ง พื้(cid:11) (cid:12) นที่(cid:14) (cid:8)` | `เป็น ฝั่ง พื้ นที่` |
| both | ✓ | ✓ | `เป็น ฝั่ง พื้ นที่` | `เป็ น ฝั่ ง พื้ นที่` | ✓ | `เป็ น ฝั่ง พื้ นที่` | `เป็ น ฝั ่ ง พื ้ นที ่` | ✓ |
| nospan | ✓ | ✓ | `เป็ น ฝั่ ง พื้ นที่` | `เป็ น ฝั ่ ง พื้ นที่` | ✓ | `เป็ น ฝั่ง พื้ นที่` | `เป็ น ฝั ่ ง พื ้ นที ่` | ✓ |

### `lao-ligature`: HO+LO ligature first used in a cluster that can't be split (LaoSangamMN)

Source: `ເຫຼົ່າ ພືດ ຫຼື ແຫຼ່ງ`

| build | PDFKit | pdf.js | PDFium | poppler | MuPDF | Ghostscript | pdfminer | pypdf |
|---|---|---|---|---|---|---|---|---|
| main | `ເຫຼົ່າ ພືດ ຫຼົ່ ແຫຼົ່ງ` | `ເຫຼົ່າ ພືດ ຫຼົ່ ແຫຼົ່ງ` | ✓ | ✓ | ✓ | `ເᵦᶄາ ພືດ ᵦᶄ ແᵦᶄ ງ` | `ເຫຼົ່(cid:3)າ ພື(cid:7)ດ ຫຼົ່(cid:7) ແຫຼົ່(cid:10)ງ` | `ເຫຼົ່າ ພືດ ຫຼົ່ ແຫຼົ່ ງ` |
| typst | `ເຫຼົ່າ ພືດ ຫຼົ່ ແຫຼົ່ງ` | `ເຫຼົ່າ ພືດ ຫຼົ່ ແຫຼົ່ງ` | ✓ | ✓ | ✓ | `ເᵦᶄາ ພືດ ᵦᶄ ແᵦᶄ ງ` | `ເຫຼົ່(cid:3)າ ພື(cid:7)ດ ຫຼົ່(cid:7) ແຫຼົ່(cid:10)ງ` | `ເຫຼົ່າ ພືດ ຫຼົ່ ແຫຼົ່ ງ` |
| both | `ເຫຼົ່າ ພືດ ຫຼົ່ື ແຫຼົ່ງ` | `ເຫຼົ່າ ພືດ ຫຼົ່ື ແຫຼົ່ງ` | ✓ | ✓ | `ເຫຼົ່າ ພືດ ຫຼືື ແຫຼ່ງ` | `ເᵦᶄາ ພືດ ᵦᶄື ແᵦᶄ ງ` | `ເຫຼົ່(cid:3)າ ພືດ ຫຼົ່ື ແຫຼົ່(cid:10)ງ` | `ເຫຼົ່າ ພືດ ຫຼົ່ື ແຫຼົ່ ງ` |
| nospan | `ເຫຼົ່າ ພືດ ຫຼົ່ື ແຫຼົ່ງ` | `ເຫຼົ່າ ພືດ ຫຼົ່ື ແຫຼົ່ງ` | ✓ | ✓ | `ເຫຼົ່າ ພືດ ຫຼືື ແຫຼ່ງ` | `ເᵦᶄາ ພືດ ᵦᶄື ແᵦᶄ ງ` | `ເຫຼົ່(cid:3)າ ພືດ ຫຼົ່ື ແຫຼົ່(cid:10)ງ` | `ເຫຼົ່າ ພືດ ຫຼົ່ື ແຫຼົ່ ງ` |

## 3. Rewrites of typst-thai-krilla PDFs

### `raised`: `ทั้งสิ้น เอเชียตะวันตก`

| variant | PDFium | poppler | MuPDF | PDFKit |
|---|---|---|---|---|
| as made | `ทั้งทั้ สิ้น เอเ สิ้ ชียตะ ชี วันตก` | `ทั้งสิ้น เอเชียตะวันตก` | `ทั้งสิ้น เอเชียตะวันตก` | `ทั้งสิ้น เอเชียตะวันตก` |
| no /ActualText | `ทัง้ สิน เอเ ้ ชยตะ ี วันตก` | `ทัง ้ สิน ้ เอเชียตะวันตก` | `ทั้งสิ้น เอเชียตะวันตก` | `ทั้งสิ้น เอเชียตะวันตก` |
| text rise | `ทั้งทั้ สิ้น เอเ สิ้ ชียตะ ชี วันตก` | `ทั้งสิ้น เอเชียตะวันตก` | `ทั้งสิ้น เอเชียตะวันตก` | `ทั้งสิ้น เอเชียตะวันตก` |
| one TJ | `ทั้งสิ้น เอเชียตะวันตก` | `ทั้งสิ้น เอเชียตะวันตก` | `ทั้งสิ้น เอเชียตะวันตก` | `ทั้งสิ้น เอเชียตะวันตก` |

### `space-only`: `ธิ มี`

| variant | PDFium | poppler | MuPDF | PDFKit |
|---|---|---|---|---|
| as made | `ธิมี` | `ธิ มี` | `ธิ มี` | `ธิ มี` |
| space in the TJ before it | `ธิ มี` | `ธิ มี` | `ธิ มี` | `ธิ มี` |
| mark removed | `ธ มี` | `ธ มี` | `ธ มี` | `ธ มี` |

### `lao-ligature`: `ເຫຼົ່າ ພືດ ຫຼື`

| variant | PDFium | poppler | MuPDF | PDFKit |
|---|---|---|---|---|
| as made | `ເຫຼົ່າ ພືດ ຫຼື` | `ເຫຼົ່າ ພືດ ຫຼື` | `ເຫຼົ່າ ພືດ ຫຼືື` | `ເຫຼົ່າ ພືດ ຫຼົ່ື` |
| no ToUnicode for ◌ື | `ເຫຼົ່າ ພືດ ຫຼື` | `ເຫຼົ່າ ພືດ ຫຼື` | `ເຫຼົ່າ ພືດ ຫຼື` | `ເຫຼົ່າ ພດ ຫຼົ່` |
