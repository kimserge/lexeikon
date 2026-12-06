#!/usr/bin/env python3
"""Gismondi (b-gis): page images and scan fragments of the entries.

  python3 tools/gis/scan.py --img <folder with giNNNN.jpg> 3 4 …
      -> data/gis-scan/gNNNN.webp (the page, 1200 px wide) and tools/gis/scan/gNNNN.json
         {"<hw>|<page>": ["gNNNN:x0,y0,x1,y1", …]}  (thousandths of the page width)

Scan file ↔ page: gi0003 … gi0013 = p. 3–13; gi0014 and gi0015 are two photographs of p. 14
(gi0015, sharper, is used); from p. 14 on, file = page + 1 (gi0068 = p. 67).

Entries are found by the hanging indent: an entry starts at the left edge of its column, its
continuation lines are indented. Lines are found by the horizontal ink profile of each column;
the column rule is the longest vertical stroke in the middle of the page. The number of entry
starts must equal the number of entries of tools/gis/src/pNNN.txt (without «S inline»); otherwise
the page is reported and not cut. An entry running from the left column into the right one, or
onto the next page, gets one fragment per piece.
"""
import json, os, sys, glob, re
import numpy as np
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import build


def file_of(page):
    return page if page <= 13 else page + 1      # p. 14: the second, sharper photograph (gi0015)


def lines_of(ink, x0, x1, y0, y1):
    """text lines of a column: peaks of the smoothed ink profile, at least 38 px apart (line pitch ≈ 54 px)"""
    prof = ink[y0:y1, x0:x1].sum(1).astype(float)
    k = np.ones(17) / 17
    sm = np.convolve(prof, k, mode='same')
    thr = max(3, .01 * (x1 - x0))
    order = np.argsort(-sm)
    peaks = []
    for i in order:
        if sm[i] < thr:
            break
        if all(abs(i - j) >= 38 for j in peaks):
            peaks.append(i)
    peaks.sort()
    res = []
    for i in peaks:
        c = y0 + i
        band = ink[c - 12:c + 12, x0:x1].sum(0)
        cols = np.where(band > 0)[0]
        full = np.where(ink[c - 26:c + 24, x0:x1].sum(0) > 0)[0]
        if len(cols):
            res.append((c - 27, c + 25, x0 + cols[0], x0 + full[-1]))
    return res


def deskew(im):
    """rotate so that the column rule is vertical"""
    a = np.asarray(im) < 75
    h, w = a.shape
    pts = []
    for y in range(int(h * .15), int(h * .85), 40):
        band = a[y:y + 40, int(w * .35):int(w * .65)].sum(0)
        x = int(np.argmax(band))
        if band[x] >= 30:
            pts.append((y + 20, int(w * .35) + x))
    if len(pts) < 8:
        return im
    ys, xs = np.array(pts).T.astype(float)
    k, c = np.polyfit(ys, xs, 1)
    r = xs - (k * ys + c); good = np.abs(r) < 8
    k, c = np.polyfit(ys[good], xs[good], 1)
    ang = np.degrees(np.arctan(k))
    return im.rotate(-ang, resample=Image.BICUBIC, fillcolor=255, center=(c + k * h / 2, h / 2))


def page_lines(path):
    im = ImageOps.autocontrast(Image.open(path).convert('L'))
    im = deskew(im)
    a = np.asarray(im)
    ink = a < 75
    h, w = ink.shape
    core = ink[:, int(w * .1):int(w * .9)].sum(1)
    ys = np.where(core > w * .01)[0]
    ys = ys[(ys > h * .03) & (ys < h * .97)]
    y0, y1 = ys[0], min(h, ys[-1] + 60)
    cnt = ink[y0:y1].sum(0).astype(float)
    def run(x):   # longest vertical stroke (allowing small gaps) in columns x-1..x+1
        col = ink[y0:y1, x - 1:x + 2].any(1).astype(int)
        best = cur = gap = 0
        for v in col:
            if v:
                cur += 1 + gap; gap = 0
            else:
                gap += 1
                if gap > 6:
                    cur = gap = 0
            best = max(best, cur)
        return best
    cand = sorted(range(int(w * .3), int(w * .7)),
                  key=lambda x: cnt[x] - .5 * (cnt[x - 15:x - 4].mean() + cnt[x + 4:x + 15].mean()))[-12:]
    rule = max(cand, key=run)
    cc = ink[y0:y1].sum(0)
    xs = np.where((cc > (y1 - y0) * .01) & (cc < (y1 - y0) * .6))[0]
    frac = ink[y0:y1].mean(0)
    lx = [x for x in range(0, rule - 200) if frac[x] > .3]
    rx = [x for x in range(rule + 200, w) if frac[x] > .3]
    xl = (max(lx) + 6) if lx else 0
    xr = (min(rx) - 6) if rx else w
    L = lines_of(ink, max(xl, rule - int(.5 * w)), rule - 8, y0, y1)
    R = lines_of(ink, rule + 7, min(xr, rule + int(.5 * w)), y0, y1)
    # drop the running head (page number and letter) above the first full line
    def body(ls):
        return [l for l in ls if l[3] - l[2] > 120 or l is not ls[0]]
    def nohead(ls):
        ls = [l for l in ls if l[3] - l[2] > 34]
        if len(ls) > 3:
            ink_of = [int(ink[l[0]:l[1], l[2]:l[3]].sum()) for l in ls]
            med = sorted(ink_of)[len(ink_of) // 2]
            while ls and ink_of[0] < .35 * med and ls[0][0] < ys[0] + 120:
                ls, ink_of = ls[1:], ink_of[1:]
        return ls
    return im, w, h, nohead(L), nohead(R)


def starts(ls, tol=7):
    """lines flush with the (possibly skewed) left edge of the column"""
    if not ls:
        return []
    y = np.array([(l[0] + l[1]) / 2 for l in ls]); x = np.array([float(l[2]) for l in ls])
    keep = np.ones(len(x), bool)
    for _ in range(6):
        A = np.vstack([y[keep], np.ones(keep.sum())]).T
        k, c = np.linalg.lstsq(A, x[keep], rcond=None)[0]
        res = x - (k * y + c)
        keep = res <= max(2.5, np.percentile(res[keep], 40))
    return [i for i in range(len(ls)) if res[i] <= tol]


def residuals(ls):
    """indent of each line over the local left edge (25th percentile of the starts of nearby lines)"""
    if not ls:
        return []
    x = np.array([float(l[2]) for l in ls])
    r = np.zeros(len(x))
    for i in range(len(x)):
        win = x[max(0, i - 7):i + 8]
        r[i] = x[i] - np.percentile(win, 10)
    return r


def frag(w, n, ls, xb=None):
    """fragment of lines ls; xb = (left, right) of the column: every fragment spans the whole column, so the
    app shows all of them at one scale (a short line is not blown up to the card width)"""
    a, b = ls[0][0] - 6, ls[-1][1] + 6
    x0, x1 = (xb[0] - 8, xb[1] + 8) if xb else (min(l[2] for l in ls) - 8, max(l[3] for l in ls) + 8)
    k = 1000 / w
    return f'g{n:04d}:{round(x0 * k)},{round(a * k)},{round(x1 * k)},{round(b * k)}'


def expect(b):
    """expected number of printed lines of an entry (≈ 40 Latin characters per column line)"""
    t = ' '.join(r for t, r in b['lines'] if t in ('H', 'G', 'X', 'R') or t.startswith('G#'))
    t = re.sub(r'_|\(\?Lê\)|↗ ', '', t)
    syr = len(re.findall(r'[ܐ-ܯ]', t)); lat = len(t) - len(re.findall(r'[ܐ-ݏ̀-ͯ]', t))
    return max(1.0, (syr * 1.15 + lat) / 41)


def assign(lines, res, blocks, T=7):
    """DP: split the line sequence into len(blocks) consecutive runs; a run should start at a line
    flush left (small residual) and have about the expected number of lines"""
    n, m = len(lines), len(blocks)
    E = [expect(b) for b in blocks]
    INF = 1e18
    D = [[INF] * (n + 1) for _ in range(m + 1)]; P = [[0] * (n + 1) for _ in range(m + 1)]
    lead = 0
    D[0][0] = 0
    for j in range(1, m + 1):
        for i in range(j, n + 1):           # entry j ends before line i
            best, arg = INF, 0
            for k in range(max(j - 1, i - 12), i):    # entry j covers lines k..i-1
                if D[j - 1][k] >= INF:
                    continue
                inner = sum(1 for q in range(k + 1, i) if res[q] <= T and lines[q][0] == lines[k][0])
                c = D[j - 1][k] + (i - k - E[j - 1]) ** 2 * 0.6 + (150 if res[k] > T else 0) + 60 * inner
                if c < best:
                    best, arg = c, k
            D[j][i], P[j][i] = best, arg
    # allow leading continuation lines (end of the previous page's entry)
    best, start = INF, 0
    i, j = n, m
    cuts = []
    while j > 0:
        k = P[j][i]; cuts.append((k, i)); i, j = k, j - 1
    return cuts[::-1]


def main(argv):
    img = argv[argv.index('--img') + 1]
    pages = [int(x) for x in argv if x.isdigit()]
    os.makedirs(os.path.join(ROOT, 'data', 'gis-scan'), exist_ok=True)
    os.makedirs(os.path.join(HERE, 'scan'), exist_ok=True)
    for p in pages:
        src = os.path.join(HERE, 'src', f'p{p:03d}.txt')
        blocks = [b for b in build.parse(src) if b['page'][0] == p and ('S', 'inline') not in b['lines']]
        f = os.path.join(img, f'gi{file_of(p):04d}.jpg')
        im, w, h, L, R = page_lines(f)
        seq = [(0, l) for l in L] + [(1, l) for l in R]
        XB = [(min(l[2] for l in ls), max(l[3] for l in ls)) if ls else None for ls in (L, R)]
        rL = residuals(L); rR = residuals(R)
        res = list(rL) + list(rR)
        big = sorted(r for r in res if r > 6)
        T = .0138 * w                  # flush ≤ 22 px of a 1600 px page; the hanging indent is ≈ 27–42 px
        # leading lines before the first flush-left line = end of the previous page's entry
        lead = 0
        while lead < len(seq) and res[lead] > T:
            lead += 1
        body = seq[lead:]; rb = res[lead:]
        if len(body) < len(blocks):
            print(f'p. {p}: {len(body)} lines for {len(blocks)} entries — not cut'); continue
        cuts = assign(body, rb, blocks, T)
        out = {}
        for b, (k, i) in zip(blocks, cuts):
            run = body[k:i]
            frs = [frag(w, p, [l for c2, l in run if c2 == c], XB[c]) for c in (0, 1) if any(c2 == c for c2, _ in run)]
            out[f"{b['hw']}|{p}"] = frs
        if lead:
            pj = os.path.join(HERE, 'scan', f'g{p - 1:04d}.json')
            if os.path.exists(pj):
                Pj = json.load(open(pj, encoding='utf-8'))
                if Pj:
                    last = list(Pj)[-1]
                    Pj[last] = [y for y in Pj[last] if not y.startswith(f'g{p:04d}:')] + [frag(w, p, [l for _, l in seq[:lead]], XB[seq[0][0]])]
                    json.dump(Pj, open(pj, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        bad = [b['hw'] for b, (k, i) in zip(blocks, cuts) if rb[k] > T]
        if bad:
            print(f'p. {p}: entries starting on an indented line (check): ' + ', '.join(bad))
        json.dump(out, open(os.path.join(HERE, 'scan', f'g{p:04d}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        im.convert('L').resize((1200, round(1200 * h / w)), Image.LANCZOS).save(
            os.path.join(ROOT, 'data', 'gis-scan', f'g{p:04d}.webp'), quality=72)
        print(f'p. {p}: {len(blocks)} entries cut')


if __name__ == '__main__':
    main(sys.argv[1:])
