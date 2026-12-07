---
name: djvu-to-pdf
description: Convert a DjVu file (book, CSCO volume, scan) to a searchable PDF plus a plain-text file, keeping the DjVu text layer or OCR-ing pages that have none. Use whenever a DjVu has to be read, searched or quoted.
---

# DjVu → searchable PDF

Use this whenever the user points to a `.djvu` (attached, in Dropbox, on their computer) and something in it has to be read, searched, quoted or checked — e.g. "find the passage on Juvenal in the CSCO volume". Reading a DjVu directly is not possible; convert first, then read the `.txt` or the PDF.

## Steps

1. **Get the file into the workspace.** Attached → use it. Dropbox → `download_link` for the path, then `curl -s -o in.djvu "<url>"` in a fresh directory (the link is single-use). Never modify the user's original; work on a copy.
2. **Check the tools** (install only what is missing):
   ```bash
   which ddjvu djvused djvudump djvutxt tesseract || sudo apt-get install -y djvulibre-bin tesseract-ocr
   python3 -c "import img2pdf, pypdf, reportlab, PIL" || pip install --break-system-packages img2pdf pypdf reportlab pillow
   tesseract --list-langs   # add packs if needed: apt-get install tesseract-ocr-lat tesseract-ocr-grc …
   ```
3. **Look before converting.** `djvutxt in.djvu | head` — empty output means no text layer (OCR will be needed). `djvused in.djvu -e n` gives the page count.
4. **Convert** with the script kept in this repository (`tools/djvu2pdf/djvu2pdf.py`; if the repo is not checked out, fetch it from https://raw.githubusercontent.com/kimserge/lexeikon/main/tools/djvu2pdf/djvu2pdf.py):
   ```bash
   python3 tools/djvu2pdf/djvu2pdf.py   # path relative to the lexeikon repo root in.djvu -o out.pdf --lang eng+fra --jobs 8
   ```
   - `--pages 200-215` converts only part of a large volume (fastest way to answer a targeted question: OCR the index or a likely range first, then the pages found).
   - `--lang` = Tesseract languages matching the volume: CSCO translations `eng`/`fra`/`lat`/`deu`; Greek texts `grc`; Russian `rus`. Combine with `+`.
   - `--ocr auto` (default): pages with a DjVu text layer keep it (invisible text at the original word positions, nothing re-recognised); pages without one are OCR-ed. `--ocr always` forces OCR; `--ocr never` keeps image-only pages.
   - Output: `out.pdf` (searchable) and `out.txt` (all text, one block per page headed `=== page N ===`).
5. **Search and read.** `grep -n -i "juvenal" out.txt`, then read the surrounding pages in `out.txt`; render a page image (`pdftoppm -f N -l N -r 100 -png out.pdf pg`) when the layout matters (bilingual columns, footnotes, Greek/Coptic).
6. **Report** page numbers as printed in the book (the running numbers in the text), not DjVu page indices, and say when the text came from OCR, since OCR errors are possible in quotations.
7. If the user wants the PDF itself, deliver it with SendUserFile (or write it back next to the original in Dropbox if they ask); otherwise the conversion is just a working step.

## Notes
- Non-Latin scripts: invisible text uses DejaVu Sans (Greek, Cyrillic); Ethiopic, Syriac, Coptic need OCR models Tesseract does not ship — keep `--ocr never` for those pages and read them as images.
- Large volumes (300+ pages) at native 300–600 dpi take a few minutes with `--jobs 8`; prefer `--pages` for targeted look-ups.
