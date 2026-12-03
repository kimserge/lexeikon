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
import glob, os, re, sys, subprocess, tempfile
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
    im = Image.open(os.path.join(src, f'HighRes_32882013057610_{page + LEAF:04d}.jp2')).convert('L')
    a = np.array(im) < 150                      # scale so that the text block is as wide as in the PDF (1310 px)
    H0 = a.shape[0]
    cols = np.where(a[H0 // 7:H0 * 6 // 7].sum(0) > 20)[0]
    k = 1310 / (cols.max() - cols.min()) if len(cols) else 1
    W, H = im.size
    return im if abs(k - 1) < 0.01 else im.resize((round(W * k), round(H * k)), Image.LANCZOS)


def render(pdf, page):
    d = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-r', '300', '-f', str(page + 18), '-l', str(page + 18), '-png', '-singlefile', pdf,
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
        for k, (l, x) in enumerate(zip(C, xs)):
            top = x <= l0 + 0.4 * STEP
            level = top or abs(x - l1) <= 0.4 * STEP
            same = top and k and abs(x - xs[k - 1]) <= 0.4 * STEP and x1s[k - 1] >= right - 8
            l['head'] = bool(level and not same)
            l['weak'] = bool(level and same)       # a head only if the count of entries asks for it
    return L


def fragments(page, L, W, units, mid):
    """units: [(key, head expected)] in page order -> {key: [bNNNN:x0,y0,x1,y1, …]}"""
    hs = [k for k, l in enumerate(L) if l['head']]
    need = sum(1 for _, h in units if h)
    weak = [k for k, l in enumerate(L) if l.get('weak')]
    if len(hs) < need and len(hs) + len(weak) == need:
        hs = sorted(hs + weak)
    if len(hs) != need:
        return None, f'p. {page}: {len(hs)} heads found (+{len(weak)} weak), {need} expected'
    starts, j = [], 0
    for key, h in units:
        if h:
            starts.append((key, hs[j])); j += 1
        else:
            starts.append((key, 0))
    frag = {}
    for n, (key, k) in enumerate(starts):
        end = starts[n + 1][1] if n + 1 < len(starts) else len(L)
        for c in (0, 1):
            s = [l for l in L[k:end] if l['c'] == c]
            if not s:
                continue
            x0 = min(l['x0'] for l in s) - 12
            x1 = max(l['x1'] for l in s) + 18 if c else max(max(l['x1'] for l in s) + 18, mid)   # left column: up to the rule
            y0, y1 = s[0]['y0'] - 8, s[-1]['y1'] + 8
            frag.setdefault(key, []).append(f'b{page:04d}:' + ','.join(str(round(v * 1000 / W)) for v in (x0, y0, x1, y1)))
    return frag, None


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
            U.append(((f, i), not cont))
            if first:
                U += [((f, i), True) for t, r in b['lines'] if t == 'N' and re.search(r'\bleg\.|\bl\. ', r)]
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
        im.resize((1200, round(H * 1200 / W)), Image.LANCZOS).save(os.path.join(ROOT, 'data', 'brk-scan', f'b{page:04d}.webp'),
                                                                quality=60)
        L, W, mid = lines(im.point(lambda v: 0 if v < 150 else 255))
        U = units_of(page, B)
        fr, err = fragments(page, heads(L), W, U, mid)
        if err:
            print(err); continue
        done.add(page)
        for k, v in fr.items():
            frag.setdefault(k, []).extend(v)
        for (f, i), _ in U:
            print(page, dict(B)[f][i]['hw'], ';'.join(x for x in frag.get((f, i), []) if x.startswith(f'b{page:04d}')))
    if '--apply' in a:
        for f, blocks in B:
            if any(k[0] == f for k in frag):
                write_scans(f, blocks, frag, done)


if __name__ == '__main__':
    main(sys.argv[1:])
