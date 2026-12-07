#!/usr/bin/env python3
"""djvu2pdf — convert a DjVu file to a searchable PDF, keeping the text layer.

Free tools only: DjVuLibre (ddjvu, djvused, djvudump), Tesseract, img2pdf,
pypdf, reportlab, Pillow.

* If a page has a DjVu text layer, its words are written as invisible text
  at their exact positions (nothing is re-recognised).
* If a page has no text layer, it is OCR-ed with Tesseract (--ocr auto, the
  default); --ocr always forces OCR, --ocr never keeps image-only pages.
* A plain-text file (<out>.txt) is written next to the PDF, one block per
  page, headed "=== page N ===", so the text can be searched with grep.

Usage:
  djvu2pdf.py book.djvu [-o book.pdf] [--lang eng+fra] [--pages 1-20,35]
              [--ocr auto|always|never] [--jobs 4] [--dpi 0]
"""
import argparse, concurrent.futures as cf, io, os, re, shutil, subprocess, sys, tempfile

def need(*cmds):
    miss = [c for c in cmds if not shutil.which(c)]
    if miss:
        sys.exit("Missing tools: " + ", ".join(miss) +
                 "  (Debian/Ubuntu: apt install djvulibre-bin tesseract-ocr; pip install img2pdf pypdf reportlab pillow)")

def run(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, **kw)

def page_info(djvu):
    """[(width, height, dpi)] for every page, from djvudump INFO chunks."""
    out = run(["djvudump", djvu]).stdout.decode("utf-8", "replace")
    info = [(int(w), int(h), int(d)) for w, h, d in
            re.findall(r"INFO \[\d+\]\s+DjVu (\d+)x(\d+), v\d+, (\d+) dpi", out)]
    if not info:
        sys.exit("Could not read page sizes (is this a DjVu file?)")
    return info

def parse_pages(spec, n):
    if not spec:
        return list(range(1, n + 1))
    res = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        a = int(a); b = int(b) if b else a
        res += [p for p in range(a, b + 1) if 1 <= p <= n]
    return sorted(set(res))

_unesc = re.compile(r'\\(\d{3}|.)')
def _unescape(s):
    def f(m):
        g = m.group(1)
        return chr(int(g, 8)) if g.isdigit() else {"n": "\n", "t": "\t"}.get(g, g)
    return _unesc.sub(f, s)

ZONE = re.compile(r'\((word|line|para|region|column|page)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+"((?:[^"\\]|\\.)*)"')

def text_zones(djvu, p):
    """Word boxes (x0,y0,x1,y1,text) in DjVu pixel coordinates (origin bottom-left)."""
    try:
        sexp = run(["djvused", "-u", djvu, "-e", f"select {p}; print-txt"]).stdout.decode("utf-8", "replace")
    except subprocess.CalledProcessError:
        return []
    zones = ZONE.findall(sexp)
    words = [z for z in zones if z[0] == "word"]
    use = words or [z for z in zones if z[0] == "line"] or [z for z in zones if z[0] not in ("page",)] or zones
    return [(int(a), int(b), int(c), int(d), _unescape(t)) for k, a, b, c, d, t in use if _unescape(t).strip()]

def render(djvu, p, tmp, dpi_out, native_dpi):
    tif = os.path.join(tmp, f"p{p:05d}.tif")
    cmd = ["ddjvu", "-format=tiff", f"-page={p}"]
    if dpi_out:
        cmd.append(f"-scale={dpi_out}")
    run(cmd + [djvu, tif])
    return tif

FONT = None
def font():
    global FONT
    if FONT is None:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                  "/usr/share/fonts/truetype/freefont/FreeSerif.ttf",
                  "/Library/Fonts/Arial Unicode.ttf", "C:/Windows/Fonts/arialuni.ttf",
                  "C:/Windows/Fonts/arial.ttf"):
            if os.path.exists(f):
                pdfmetrics.registerFont(TTFont("Uni", f)); FONT = "Uni"; break
        else:
            FONT = "Helvetica"
    return FONT

def page_with_layer(tif, w, h, dpi, zones):
    """Image page + invisible text from the DjVu text layer."""
    import img2pdf
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from pypdf import PdfReader, PdfWriter
    pw, ph = w * 72.0 / dpi, h * 72.0 / dpi
    img = img2pdf.convert(tif, layout_fun=img2pdf.get_fixed_dpi_layout_fun((dpi, dpi)))
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(pw, ph))
    fn = font(); k = 72.0 / dpi
    for x0, y0, x1, y1, t in zones:
        bh = max((y1 - y0) * k, 1.0)
        size = bh * 0.9
        tw = stringWidth(t, fn, size) or 1.0
        to = c.beginText(); to.setTextRenderMode(3); to.setFont(fn, size)
        to.setHorizScale(max(10.0, min(1000.0, 100.0 * (x1 - x0) * k / tw)))
        to.setTextOrigin(x0 * k, y0 * k + bh * 0.15); to.textOut(t)
        c.drawText(to)
    c.showPage(); c.save()
    base = PdfReader(io.BytesIO(img)).pages[0]
    base.merge_page(PdfReader(io.BytesIO(buf.getvalue())).pages[0])
    w_ = PdfWriter(); w_.add_page(base); out = io.BytesIO(); w_.write(out)
    return out.getvalue()

def page_ocr(tif, lang, dpi):
    base = tif[:-4] + "_ocr"
    run(["tesseract", tif, base, "-l", lang, "--dpi", str(dpi), "pdf", "txt"])
    with open(base + ".pdf", "rb") as f:
        pdf = f.read()
    with open(base + ".txt", encoding="utf-8", errors="replace") as f:
        txt = f.read()
    return pdf, txt

def page_image_only(tif, dpi):
    import img2pdf
    return img2pdf.convert(tif, layout_fun=img2pdf.get_fixed_dpi_layout_fun((dpi, dpi)))

def do_page(args, djvu, p, info, tmp):
    w, h, ndpi = info[p - 1]
    zones = [] if args.ocr == "always" else text_zones(djvu, p)
    odpi = args.dpi or ndpi
    tif = render(djvu, p, tmp, args.dpi, ndpi)
    if args.dpi:
        sc = args.dpi / ndpi
        zones = [(x0 * sc, y0 * sc, x1 * sc, y1 * sc, t) for x0, y0, x1, y1, t in zones]
        w, h = round(w * sc), round(h * sc)
    if zones:
        pdf = page_with_layer(tif, w, h, odpi, zones)
        txt = run(["djvutxt", f"--page={p}", djvu]).stdout.decode("utf-8", "replace")
        how = "layer"
    elif args.ocr != "never":
        pdf, txt = page_ocr(tif, args.lang, odpi); how = "ocr"
    else:
        pdf, txt, how = page_image_only(tif, odpi), "", "image"
    os.remove(tif)
    return p, pdf, txt, how

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("djvu"); ap.add_argument("-o", "--output")
    ap.add_argument("--lang", default="eng+fra", help="Tesseract languages, e.g. eng+fra+deu+ita+lat+grc+rus")
    ap.add_argument("--pages", help="e.g. 1-20,35")
    ap.add_argument("--ocr", choices=["auto", "always", "never"], default="auto")
    ap.add_argument("--dpi", type=int, default=0, help="render resolution; 0 = native DjVu resolution")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    args = ap.parse_args()
    need("ddjvu", "djvused", "djvudump", "djvutxt")
    if args.ocr != "never":
        need("tesseract")
    from pypdf import PdfReader, PdfWriter
    djvu = os.path.abspath(args.djvu)
    out = args.output or os.path.splitext(djvu)[0] + ".pdf"
    info = page_info(djvu)
    pages = parse_pages(args.pages, len(info))
    stats = {"layer": 0, "ocr": 0, "image": 0}
    results = {}
    with tempfile.TemporaryDirectory() as tmp, cf.ThreadPoolExecutor(args.jobs) as ex:
        futs = [ex.submit(do_page, args, djvu, p, info, tmp) for p in pages]
        for i, f in enumerate(cf.as_completed(futs), 1):
            p, pdf, txt, how = f.result(); results[p] = (pdf, txt); stats[how] += 1
            print(f"\r{i}/{len(pages)} pages", end="", file=sys.stderr)
    print(file=sys.stderr)
    w = PdfWriter()
    with open(os.path.splitext(out)[0] + ".txt", "w", encoding="utf-8") as tf:
        for p in pages:
            pdf, txt = results[p]
            for pg in PdfReader(io.BytesIO(pdf)).pages:
                w.add_page(pg)
            tf.write(f"=== page {p} ===\n{txt.strip()}\n\n")
    try:
        w.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
    except TypeError:
        w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    with open(out, "wb") as f:
        w.write(f)
    print(f"{out}: {len(pages)} pages — text layer kept: {stats['layer']}, OCR: {stats['ocr']}, image only: {stats['image']}")
    print(f"text: {os.path.splitext(out)[0]}.txt")

if __name__ == "__main__":
    main()
