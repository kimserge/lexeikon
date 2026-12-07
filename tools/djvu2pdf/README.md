# djvu2pdf — DjVu → PDF с текстовым слоем

Переводит DjVu в PDF, по которому можно искать, и в простой текстовый файл (`.txt`, постранично, `=== page N ===`).

- Если у страницы есть текстовый слой DjVu, он сохраняется: слова записываются невидимым текстом на своих местах, без повторного распознавания.
- Если слоя нет, страница распознаётся Tesseract (`--lang eng+fra+deu+ita+lat+grc+rus`).
- `--pages 200-215` — только часть тома; `--ocr always|never` — принудительно распознавать или оставлять страницы картинками.

```bash
sudo apt-get install -y djvulibre-bin tesseract-ocr        # macOS: brew install djvulibre tesseract
pip install img2pdf pypdf reportlab pillow
python3 tools/djvu2pdf/djvu2pdf.py livre.djvu -o livre.pdf --lang eng+fra --jobs 8
```

Только свободные инструменты: DjVuLibre, Tesseract, img2pdf, pypdf, reportlab, Pillow. Для Claude: навык `.claude/skills/djvu-to-pdf/SKILL.md`.
