#!/usr/bin/env python3
"""Brockelmann (b-brk): page scans and per-entry scan fragments.

usage: scan.py (--img <folder of HighRes_32882013057610_NNNN.jp2> | --pdf <Brockelmann PDF>) [--apply] 791 792 …
  the archive.org JP2 scan (grey) is preferred: sharper type, vowel signs and subscripts
  - renders the page (PDF page = page + 18, 300 dpi, bitonal), writes data/brk-scan/bNNNN.webp (1200 px)
  - finds the lines of both columns and the entry heads by their indentation, matches them with the
    entries of tools/brk/src/pNNN.txt and prints the fragments (page:x0,y0,x1,y1 in thousandths of the
    page width); with --apply writes them as S lines (existing S lines kept unless --force)

Layout of the book: a root entry begins at the column margin (level 0), its following lines are indented
one step; a derived entry begins one step further in (level 1) and continues two steps in; verbal stems
(Pa., Etpa. …) are continuation lines. So a head is a line beginning at level 0 or at level 1. The book's
notes «(X … leg. Y q. v.)» are set as paragraphs at level 1 too; they belong to the entry before them
(N lines of the source). An entry carried over from the previous page has no head: it begins at the top.
"""
import glob, json, os, re, sys, subprocess, tempfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from build import parse      # noqa: E402

STEP = 22                    # indentation step at 300 dpi


LEAF = 11                   # archive.org scan (HighRes_32882013057610_NNNN.jp2): leaf = page + 11


def load(src, page):
    """page image: archive.org JP2 (grey, ~1914 px; preferred) or the PDF (bitonal, 300 dpi); scaled to
    to the text-block width the indentation constants are set for"""
    if not os.path.isdir(src):
        return render(src, page)                    # the PDF: 300 dpi, the constants' own scale
    if not os.path.exists(os.path.join(src, f'HighRes_32882013057610_{page + LEAF:04d}.jp2')):
        pdf = os.environ.get('BRK_PDF')            # no JP2 for this page: fall back to the PDF
        if pdf:
            return render(pdf, page)
    im = Image.open(os.path.join(src, f'HighRes_32882013057610_{page + LEAF:04d}.jp2')).convert('L')
    a = np.array(im) < 150                      # scale so that the text block is as wide as in the PDF (1310 px)
    H0 = a.shape[0]
    cols = np.where(a[H0 // 7:H0 * 6 // 7].sum(0) > 20)[0]
    k = 1310 / (cols.max() - cols.min()) if len(cols) else 1
    W, H = im.size
    return im if abs(k - 1) < 0.01 else im.resize((round(W * k), round(H * k)), Image.LANCZOS)


def render(pdf, page):
    d = tempfile.mkdtemp()
    pp = page + 17 if page in (454, 455) else page + 18     # the PDF lacks p. 453 (its leaf holds p. 452 again, after 455)
    subprocess.run(['pdftoppm', '-r', '300', '-f', str(pp), '-l', str(pp), '-png', '-singlefile', pdf,
                    os.path.join(d, 'p')], check=True)
    return Image.open(os.path.join(d, 'p.png')).convert('L')


def lines(im):
    a = np.array(im) < 128
    H, W = a.shape
    col = a[300:H - 100].sum(0)
    mid = 800 + int(np.argmin(col[800:1000]))
    def vrun(x):                                   # longest vertical ink run in column x
        c = np.concatenate(([0], a[:, x].astype(np.int8), [0])); d = np.diff(c)
        st, en = np.where(d == 1)[0], np.where(d == -1)[0]
        return (en - st).max() if len(st) else 0
    runs = {x: vrun(x) for x in range(mid - 60, mid + 60)}
    g = [x for x, r in runs.items() if r > 150]    # column rule: long vertical strokes only
    if g:
        mid = (min(g) + max(g)) // 2
        rule = (min(g) - 2, max(g) + 3)
        a[:, rule[0]:rule[1]] = False
    else:
        rule = (mid, mid)
    # a slanted rule: vertical strokes long only when followed across neighbouring columns
    x0r, x1r = mid - 60, mid + 60
    band = a[:, x0r:x1r]
    S = band.copy()
    for d in (1, 2):
        S[:, d:] |= band[:, :-d]; S[:, :-d] |= band[:, d:]
    for x in range(S.shape[1]):
        c = np.concatenate(([0], S[:, x].astype(np.int8), [0])); dd = np.diff(c)
        for st, en in zip(np.where(dd == 1)[0], np.where(dd == -1)[0]):
            if en - st > 150:
                band[st:en, max(0, x - 2):x + 3] = False
    # a dashed rule: thin (≤ 3 px) vertical dashes stacked in one column of the gap
    thin = band.copy()
    for d in (4,):
        wide = band[:, :-d] & band[:, d:]          # ink 4 px apart on one row: not a hairline
        thin[:, :-d] &= ~wide; thin[:, d:] &= ~wide
    for x in range(thin.shape[1]):                 # a hairline running down 40 px or more: the rule
        c = np.concatenate(([0], thin[:, x].astype(np.int8), [0])); dd = np.diff(c)
        rr = list(zip(np.where(dd == 1)[0], np.where(dd == -1)[0]))
        if any(en - st >= 40 for st, en in rr):
            for st, en in rr:
                if en - st >= 10:
                    band[st:en, x] = False
    a[:, x0r:x1r] = band
    top = int(H * 0.075)
    out = []
    for c, (x0, x1) in enumerate(((40, mid), (mid, W - 20))):
        sub = a[top:H - 40, x0:x1]
        rows = sub.sum(1)
        on = rows > 6
        L, y = [], 0
        while y < len(on):
            if on[y]:
                s = y
                while y < len(on) and on[y]:
                    y += 1
                L.append([s, y])
            y += 1
        M = []
        for s, e in L:                                   # vowel signs and dots join their line
            if M and (e - s < 16 or M[-1][1] - M[-1][0] < 16) and s - M[-1][1] < 10:
                M[-1][1] = e
            else:
                M.append([s, e])
        R = []
        for s, e in M:                                   # two touching lines: cut at the lightest row
            while e - s > 62:
                k = s + 30 + int(np.argmin(rows[s + 30:min(e, s + 60)]))
                R.append([s, k]); s = k
            R.append([s, e])
        for s, e in R:
            prof = sub[s:e].sum(0)
            dense = np.convolve(prof, np.ones(6), 'same') > 14      # ignore specks before the line
            xs = np.where(dense & (prof > 0))[0]
            if len(xs) and e - s >= 12:
                out.append({'c': c, 'y0': s + top, 'y1': e + top, 'x0': x0 + int(xs[0]), 'x1': x0 + int(xs[-1])})
    return out, W, rule[1]


COLGAP = 675                 # level 0 of the right column minus level 0 of the left one (300 dpi)


def deskew(C):
    """slope that lines most line beginnings up; returns corrected x0 and x1"""
    ym = sum(l['y0'] for l in C) / len(C)
    best, sl = 0, 0.0
    for k in range(-30, 31):
        s = k * 0.002
        xs = [l['x0'] - s * (l['y0'] - ym) for l in C]
        n = max(sum(abs(y - x) <= 3 for y in xs) for x in xs)
        if n > best or (n == best and abs(s) < abs(sl)):
            best, sl = n, s
    return [l['x0'] - sl * (l['y0'] - ym) for l in C], [l['x1'] - sl * (l['y0'] - ym) for l in C]



def unshift(xs, x1s):
    """a stretch of a column shifted sideways on the scan (a fold): where the right margin of the justified
    lines and the left edge both move by the same amount, move the lines back"""
    xs, x1s = list(xs), list(x1s)
    n = len(xs)
    if n < 10:
        return xs, x1s
    right = sorted(x1s)[int(n * 0.8)]
    lo = sorted(xs)[n // 2]
    out = []
    for k in range(n):
        w1 = sorted(x1s[max(0, k - 6):k + 7]); sh = (w1[-2] if len(w1) > 1 else w1[-1]) - right
        w0 = xs[max(0, k - 6):k + 7]
        if abs(sh) > 0.8 * STEP and sum(abs((x - sh) - lo) <= 1.6 * STEP for x in w0) >= len(w0) * 0.6:
            out.append(sh)
        else:
            out.append(0)
    return [x - d for x, d in zip(xs, out)], [x - d for x, d in zip(x1s, out)]

def heads(L):
    """Skew per column (deskew). Level 0 of the page: the leftmost line of either column (the right column
    shifted by COLGAP; a lone numeral I, II … further left ignored). A head begins at level 0 (or left of
    it) or at level 1 = level 0 + 2 STEP, unless it continues a full (justified) line at the same indentation
    (a root entry set without hanging indent)."""
    cols = [[l for l in L if l['c'] == c] for c in (0, 1)]
    D = [deskew(C) if C else ([], []) for C in cols]
    gap = COLGAP
    if cols[0] and cols[1]:                         # this scan's column offset: both columns' commonest indentation
        mode = lambda xs: max(xs, key=lambda x: sum(abs(y - x) <= 3 for y in xs))
        g2 = mode(D[1][0]) - mode(D[0][0])
        if abs(g2 - COLGAP) <= 35:
            gap = g2
        else:                                       # the columns' level 0: their leftmost lines
            lo = lambda xs: (lambda w: w[1] if w[1] - w[0] > 8 else w[0])(sorted(xs))
            g3 = lo(D[1][0]) - lo(D[0][0])
            if abs(g3 - COLGAP) <= 45:
                gap = g3
    cand = sorted(list(D[0][0]) + [x - gap for x in D[1][0]])
    o = cand[1] if len(cand) > 1 and cand[1] - cand[0] > 8 else cand[0]
    for c, (C, (xs, x1s)) in enumerate(zip(cols, D)):
        if not C:
            continue
        l0 = o + c * gap
        right = sorted(x1s)[int(len(C) * 0.8)]
        near = lambda t, r: [x for x in xs if abs(x - t) <= r]
        r0 = near(l0, 0.5 * STEP); l0 = sorted(r0)[len(r0) // 2] if r0 else l0      # refine the levels on the
        r1 = near(l0 + 2 * STEP, 0.6 * STEP); l1 = sorted(r1)[len(r1) // 2] if r1 else l0 + 2 * STEP   # lines themselves
        local = lambda k, l0=l0: l0
        for k, (l, x) in enumerate(zip(C, xs)):
            lk = local(k); l1k = l1 + (lk - l0)
            top = x <= lk + 0.4 * STEP
            level = top or abs(x - l1k) <= 0.4 * STEP
            same = top and k and abs(x - xs[k - 1]) <= 0.4 * STEP and x1s[k - 1] >= right - 8
            l['head'] = bool(level and not same); l['top'] = bool(top); l['dx'] = int(x - lk)
            l['weak'] = bool(level and same)       # a head only if the count of entries asks for it
    return L




def latin(t):
    """the Latin letters and digits of a text, as OCR of the scan line would give them"""
    t = re.sub(r'_([^_]+)_', r'\1', t)
    t = re.sub(r'[\u0700-\u074f\u0590-\u05ff\u0600-\u06ff\u0370-\u03ff\u1f00-\u1fff⟨⟩]+', ' ', t)
    t = t.translate(str.maketrans('₀₁₂₃₄₅₆₇₈₉', '0123456789'))
    return re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip()


def ocr_lines(im, L):
    import pytesseract
    out = []
    for l in L:
        c = im.crop((l['x0'] - 4, l['y0'] - 4, l['x1'] + 4, l['y1'] + 4))
        try:
            t = pytesseract.image_to_string(c, lang='eng', config='--psm 7')
        except Exception:
            t = ''
        out.append(latin(t))
    return out


def align(texts, starts, cand):
    """heads by the text: each entry's head is the line whose OCR begins like the entry's text; lines
    in order; candidate lines (by indentation) preferred"""
    from difflib import SequenceMatcher
    n, m = len(texts), len(starts)
    def sc(k, u):
        if k not in cand:
            return -5.0
        a, b = texts[k][:36], starts[u][:36]
        if not a or not b:
            return 0.0
        r = max(SequenceMatcher(None, a[i:i + len(b)], b).ratio() for i in range(0, min(12, len(a)) + 1, 2))
        return r
    NEG = -1e9
    dp = [[NEG] * n for _ in range(m)]; bk = [[-1] * n for _ in range(m)]
    for k in range(n):
        dp[0][k] = sc(k, 0)
    for u in range(1, m):
        best, arg = NEG, -1
        for k in range(n):
            if k > 0 and dp[u - 1][k - 1] > best:
                best, arg = dp[u - 1][k - 1], k - 1
            if best > NEG:
                dp[u][k] = best + sc(k, u); bk[u][k] = arg
    k = max(range(n), key=lambda k: dp[m - 1][k]); path = []
    for u in range(m - 1, -1, -1):
        path.append(k); k = bk[u][k]
    return path[::-1], dp[m - 1][path[-1] if False else max(range(n), key=lambda k: dp[m - 1][k])] / max(m, 1)


def show_lines(im, L, fn):
    """the page with its lines numbered (the numbers heads.json refers to); heads found marked"""
    from PIL import ImageDraw, ImageFont
    c = im.convert('RGB'); d = ImageDraw.Draw(c)
    try:
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
    except Exception:
        f = None
    for k, l in enumerate(L):
        col = (220, 0, 0) if l.get('head') else ((0, 120, 220) if l.get('weak') else (0, 160, 0))
        d.text((l['x0'] - 48 if l['c'] == 0 else l['x1'] + 6, l['y0']), str(k), fill=col, font=f)
    c.save(fn)

def choose(cand, strong, est, n):
    """the heads among the candidate lines: as many as entries expected, the lengths (lines) of the
    entries as close as possible to their estimates from the text; leaving out a strong head costs more
    than leaving out a weak one"""
    need = len(est)
    if not need or not cand or len(cand) < need:
        return []
    cost = lambda e, k: (k - e) ** 2 / max(e, 1)
    skip = lambda c: 3.0 if c in strong else 0.3
    m = len(cand)
    pre = [0.0]
    for c in cand:
        pre.append(pre[-1] + skip(c))
    INF = float('inf')
    # dp[j][i]: best cost with the j-th head at candidate i (heads 0..j chosen)
    dp = [[INF] * m for _ in range(need)]
    bk = [[-1] * m for _ in range(need)]
    for i in range(m):
        dp[0][i] = pre[i]                                   # candidates before the first head skipped
    for j in range(1, need):
        for i2 in range(j, m):
            for i in range(j - 1, i2):
                if dp[j - 1][i] == INF:
                    continue
                v = dp[j - 1][i] + cost(est[j - 1], cand[i2] - cand[i]) + (pre[i2] - pre[i + 1])
                if v < dp[j][i2]:
                    dp[j][i2], bk[j][i2] = v, i
    best = min(range(m), key=lambda i: dp[need - 1][i] + (pre[m] - pre[i + 1]))
    path, j, i = [], need - 1, best
    while j >= 0:
        path.append(cand[i]); i = bk[j][i]; j -= 1
    return path[::-1]

def fragments(page, L, W, units, mid, texts=None):
    """units: [(key, head expected)] in page order -> {key: [bNNNN:x0,y0,x1,y1, …]}"""
    hs = [k for k, l in enumerate(L) if l['head']]
    need = sum(1 for _, h, *_ in units if h)
    weak = [k for k, l in enumerate(L) if l.get('weak')]
    if len(hs) < need and len(hs) + len(weak) == need:
        hs = sorted(hs + weak)
    if texts is not None and need:
        hu = [u for u in units if u[1]]
        path, q = align(texts, [u[3] for u in hu], set(hs) | set(weak))
        if q > 0.3:
            hs = path
    if len(hs) != need:                            # a head line begins with a Syriac word
        cand = sorted(set(hs) | set(weak))
        syr = [k for k in cand if L[k].get('syr', 1) >= 0.55]
        if len(syr) == need:
            hs = syr
        elif len(cand) >= need:
            hs = choose(cand, set(hs) & set(syr), [u[2] for u in units if u[1]], len(L)) or hs
    if len(hs) != need:
        return None, f'p. {page}: {len(hs)} heads found (+{len(weak)} weak), {need} expected'
    starts, j = [], 0
    for key, h, *_ in units:
        if h:
            starts.append((key, hs[j])); j += 1
        else:
            starts.append((key, 0))
    frag = {'__starts': starts}
    for n, (key, k) in enumerate(starts):
        end = starts[n + 1][1] if n + 1 < len(starts) else len(L)
        hmed = sorted(l['y1'] - l['y0'] for l in L)[len(L) // 2] if L else 0
        foot = {id(l) for c in (0, 1) for l in [x for x in L if x['c'] == c][-1:] if l['y1'] - l['y0'] < 0.75 * hmed
                and l['y0'] > max(x['y0'] for x in L) - 3 * hmed}      # the page's footer (signature) line
        for c in (0, 1):
            s = [l for l in L[k:end] if l['c'] == c and id(l) not in foot]
            if not s:
                continue
            x0 = min(l['x0'] for l in s) - 12
            x1 = max(l['x1'] for l in s) + 18 if c else max(max(l['x1'] for l in s) + 18, mid)   # left column: up to the rule
            y0, y1 = s[0]['y0'] - 8, s[-1]['y1'] + 8
            frag.setdefault(key, []).append(f'b{page:04d}:' + ','.join(str(round(v * 1000 / W)) for v in (x0, y0, x1, y1)))
    return frag, None


def section_order(L, U, B):
    """a page where a new letter begins (an entry whose head is the letter alone): the letter's heading
    spans the page, so the page reads left column above it, right column above it, then both columns
    below it. Returns the line order for reading, or None."""
    hws = [dict(B)[f][i]['hw'] for (f, i), *_ in U]
    if not any(re.fullmatch(r'(?:\d\. )?[\u0710-\u072f]', h) for h in hws):
        return None
    ys = sorted(set(y for l in L for y in range(l['y0'], l['y1'])))
    if not ys:
        return None
    top, bot = min(ys), max(ys)
    occ = set(ys)
    best, br = 0, None
    y = top
    while y < bot:                               # the widest band empty in both columns
        if y not in occ:
            s0 = y
            while y < bot and y not in occ:
                y += 1
            if y - s0 > best:
                best, br = y - s0, (s0 + y) // 2
        y += 1
    hmed = sorted(l['y1'] - l['y0'] for l in L)[len(L) // 2]
    if br is None or best < 1.2 * hmed:
        return None
    key = lambda k: (L[k]['y0'] >= br, L[k]['c'], L[k]['y0'])
    order = sorted(range(len(L)), key=key)
    return order if order != list(range(len(L))) else None


def units_of(page, blocks_by_file):
    """entries present on the page, in order: the one carried over from the page before (no head), the
    entries of the page (a head each; «(cont. p. N)» with N < page: no head) and the notes «(… leg. …)»
    set as paragraphs of their own (a head each, fragment of their entry)"""
    U = []
    for f, blocks in blocks_by_file:
        for i, b in enumerate(blocks):
            if not (b['page'][0] <= page <= b['page'][1]):
                continue
            first = f.endswith(f'p{page}.txt')
            cont = not first or any(t == 'N' and r.startswith('(cont. p.') and int(re.findall(r'\d+', r)[0]) < page
                                    for t, r in b['lines'][:1])
            notes = [r for t, r in b['lines'] if t == 'N' and re.search(r'\bleg\.|\bl\. ', r) and not r.startswith('(Add.')] if first else []
            body = sum(len(r) for t, r in b['lines'] if t not in 'SW' and r not in notes) + len(b['hw']) + 2
            first_txt = next((r for t, r in b['lines'] if t[:1] in 'GEP' and r.strip()), '')
            U.append(((f, i), not cont, max(1, round(body / 40)), latin(first_txt)))
            U += [((f, i), True, max(1, round(len(r) / 40)), latin(r)) for r in notes]
    return U


def write_scans(f, blocks, frag, done):
    """S line of each block: fragments found now; those of pages not processed now are kept"""
    txt = open(f, encoding='utf-8').read().rstrip('\n').split('\n')
    out, bi = [], -1
    def s_line(i):
        old = [x for t, r in blocks[i]['lines'] if t == 'S' for x in r.split(';') if x]
        keep = [x for x in old if int(x[1:5]) not in done]
        new = sorted(keep + frag.get((f, i), []), key=lambda x: x[:5])
        return 'S ' + ';'.join(new) if new else None
    for ln in txt + ['']:
        if ln.startswith('= '):
            bi += 1
        elif ln.startswith('S '):
            continue
        if ln == '' and bi >= 0 and out and out[-1] != '':
            sl = s_line(bi)
            if sl:
                out.append(sl)
        out.append(ln)
    open(f, 'w', encoding='utf-8').write('\n'.join(out).rstrip('\n') + '\n')


LV = {}


def main(a):
    pdf = a[a.index('--pdf') + 1] if '--pdf' in a else a[a.index('--img') + 1]
    pages = [int(x) for x in a if x.isdigit()]
    os.makedirs(os.path.join(ROOT, 'data', 'brk-scan'), exist_ok=True)
    files = sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt')))
    B = [(f, parse(f)) for f in files]
    frag, done = {}, set()
    for page in pages:
        im = load(pdf, page)
        W, H = im.size
        bw = im.point(lambda v: 0 if v < 150 else 255)
        L, W, mid = lines(bw)
        A = np.array(bw) < 128
        for l in L:                                 # Syriac at the line start: one connected baseline stroke
            r = A[l['y0']:l['y1'], l['x0']:l['x0'] + 90]
            if r.size:
                base = int(np.argmax(r.sum(1)))
                l['syr'] = float(r[max(0, base - 2):base + 3].any(0).mean())
        U = units_of(page, B)
        order = section_order(L, U, B)              # a new letter begins: the page is set in two sections
        texts = ocr_lines(bw, L) if '--ocr' in a else None
        L = heads(L)
        if order:
            for l in L:                              # the ornament over the letter's heading: not a head
                if l['x1'] - l['x0'] < 90 and l['y1'] - l['y0'] < 40 and not l.get('syr', 0) > 0.9:
                    l['orn'] = True
            order = [k for k in order if not L[k].get('orn')]
            L = [L[k] for k in order]
        hf = os.path.join(HERE, 'heads.json')       # head lines set by hand (numbers as --show draws them)
        HJ = json.load(open(hf)) if os.path.exists(hf) else {}
        if str(page) in HJ:
            hj = list(HJ[str(page)])
            if order:                                # heads.json counts the lines column by column
                hj = [order.index(k) for k in hj if k in order]
            need = sum(1 for u in U if u[1])
            if len(hj) == need + 1 and U and not U[0][1] and min(hj) == 0:   # the line of the entry carried over listed too
                hj = sorted(hj)[1:]
            for k, l in enumerate(L):
                l['head'] = k in hj; l['weak'] = False
        for l in L:
            if l.get('orn'):
                l['head'] = l['weak'] = False
        if '--show' in a:
            show_lines(bw, L, f'/tmp/lines_{page}.png')
        fr, err = fragments(page, L, W, U, mid, texts if str(page) not in HJ else None)
        if err:
            print(err); continue
        done.add(page)
        starts = fr.pop('__starts')
        if '--levels' not in a and '--apply' in a:  # the page image the fragments are measured on, only then
            im.resize((1200, round(H * 1200 / W)), Image.LANCZOS).save(
                os.path.join(ROOT, 'data', 'brk-scan', f'b{page:04d}.webp'), quality=60)
        if '--levels' in a:                         # the printed level of each entry's first line
            lv = {}
            for key, k in starts:
                h = next(u[1] for u in U if u[0] == key)
                nx = L[k + 1] if k + 1 < len(L) and L[k + 1]['c'] == L[k]['c'] and not L[k + 1]['head'] else None
                lv[key] = [h and L[k].get('dx'), L[k]['y0'], L[k]['c'], nx.get('dx') if h and nx else None]
            LV[str(page)] = [lv[u[0]] for u in U]
            continue
        for k, v in fr.items():
            frag.setdefault(k, []).extend(v)
        for (f, i), *_ in U:
            print(page, dict(B)[f][i]['hw'], ';'.join(x for x in frag.get((f, i), []) if x.startswith(f'b{page:04d}')))
    if '--levels' in a:
        json.dump(LV, open('/tmp/levels_dx.json', 'w'))
    if '--apply' in a:
        for f, blocks in B:
            if any(k[0] == f for k in frag):
                write_scans(f, blocks, frag, done)


if __name__ == '__main__':
    main(sys.argv[1:])
