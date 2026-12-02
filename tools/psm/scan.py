#!/usr/bin/env python3
"""Payne Smith (b-psm): cut scan fragments per entry (same method as tools/tch/scan.py).

  python3 tools/psm/scan.py --img <dir> [--name ro{:04d}.jpg] [--offset 0] 3 4 … 33
  python3 tools/psm/scan.py --pdf <Payne-Smith_A-H.pdf> --offset N 3 4 …
  python3 tools/psm/scan.py --webp 108 109 …        (re-cut from data/psm-scan/pNNNN.webp; for checking)

For each book page N:
  - reads the page image (file name pattern --name with N + --offset, or PDF page N + --offset),
    writes data/psm-scan/pNNNN.webp (1200 px wide, grey) unless --webp;
  - finds the two columns and the entries by their hanging indent (tools/tch/scan.segment);
  - maps the fragments in reading order to the entries of tools/psm/src/*.txt covering the page;
  - writes tools/psm/scan/pNNNN.json: {headword: ["N:x0,y0,x1,y1", …]} in thousandths of the width.
Then `python3 tools/psm/scan.py --apply` writes the fragments into the S lines of tools/psm/src
(an existing S line is kept unless --force), and build.py puts them on the page line of the card.
"""
import json, os, re, subprocess, sys, tempfile, glob
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
import importlib.util
_spec = importlib.util.spec_from_file_location('tch_scan', os.path.join(ROOT, 'tools', 'tch', 'scan.py'))
T = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(T)   # tools/tch/scan.py: lines_of(), runs()
sys.path.insert(0, HERE)
from build import parse

T.HANG = 90                            # Payne Smith heads protrude about as much as Tchoubinof's at 600 dpi
TARGET_W = 4900                        # page width (px) of a 600-dpi scan: images are scaled to it first


def load(args, page):
    if '--webp' in args:
        return Image.open(os.path.join(ROOT, 'data', 'psm-scan', f'p{page:04d}.webp')).convert('L')
    off = int(args[args.index('--offset') + 1]) if '--offset' in args else 0
    if '--pdf' in args:
        d = tempfile.mkdtemp()
        subprocess.run(['pdftoppm', '-f', str(page + off), '-l', str(page + off), '-r', '600', '-gray',
                        args[args.index('--pdf') + 1], os.path.join(d, 'p')], check=True)
        return Image.open(glob.glob(os.path.join(d, '*.pgm'))[0])
    name = args[args.index('--name') + 1] if '--name' in args else 'ro{:04d}.jpg'
    return Image.open(os.path.join(args[args.index('--img') + 1], name.format(page + off))).convert('L')


def segment(im, skew=True):
    """Payne Smith: the first line of an entry is indented (a paragraph), continuation lines are flush
    left. Columns are split at the gutter (least ink in the middle; the thin rule is often skewed); the running head (catchwords and page
    number) is dropped. Returns frags with score = indent of the line in px."""
    a = np.array(im.convert('L')) < 140
    H, W = a.shape
    pr = np.convolve(a[int(H * .12):int(H * .9)].sum(0), np.ones(41), 'same')
    m0, m1 = int(W * .35), int(W * .65)
    rule = m0 + int(np.argmin(pr[m0:m1]))                          # the gutter with its thin rule: least ink
    body = a[int(H * .15):int(H * .9)]
    xs = np.where(np.convolve(body.sum(0), np.ones(9), 'same') > body.shape[0] * .02)[0]
    xs = xs[(xs > W * .03) & (xs < W * .95)]                        # dark scan edges are not text
    L0, R0 = int(xs[0]), int(xs[-1])
    cols = [(L0, rule - 25), (rule + 25, R0)]           # keep clear of the (slightly slanted) rule
    full = T.lines_of(a, L0, R0)
    head = int(H * .085)                                            # running head: catchwords and page number
    frags = []
    for ci, (x0, x1) in enumerate(cols):
        ls = [(s, e) for s, e in T.lines_of(a, x0, x1) if s > head and e < H * .93 and e - s > 12]
        if not ls:
            continue
        left = []
        for s, e in ls:
            pr = np.convolve(a[s:e, x0:x1].sum(0), np.ones(5), 'same')
            q = np.where(pr > 2)[0]
            left.append(x0 + int(q[0]) if len(q) else x1)
        # skewed scans: the flush-left lines lie on a slanted line, the first lines of entries IND px
        # to the right of it (as tools/tch/scan.py does for hanging heads)
        L, Y = np.array(left, float), np.array([(s + e) / 2 for s, e in ls], float)
        IND = 0.019 * W
        best = None
        for sl in (np.linspace(-.04, .04, 161) if skew else [0.0]):
            r = L - sl * Y
            for q in np.sort(r)[:8]:
                cost = np.minimum(np.abs(r - q), np.abs(r - q - IND)).clip(0, 25).sum()
                if best is None or cost < best[0]:
                    best = (cost, sl, q)
        _, sl, q = best
        margin = q + sl * Y
        lo, hi = max(0, x0 - 20), min(W, x1 + 20)                    # the text may touch the gutter band
        ink = np.where(np.convolve(a[ls[0][0]:ls[-1][1], lo:hi].sum(0), np.ones(5), 'same') > 3)[0]
        bx0, bx1 = (lo + int(ink[0]), lo + int(ink[-1])) if len(ink) else (x0, x1)
        for (s, e), lx, mg in zip(ls, left, margin):
            frags.append({'col': ci, 's': int(s), 'e': int(e), 'score': int(lx - mg),
                          'box': (bx0 - 8, int(s) - 6, bx1 + 8, int(e) + 6)})
    return W, frags


def blocks_for(page):
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt'))):
        out += [b for b in parse(f) if b['page'][0] <= page <= b['page'][1]]
    return out


def align(frags, sizes, cont):
    """Choose the first lines of the entries among the indented lines so that the number of lines of
    each entry fits the length of its source text (dynamic programming). -> (cost, [indices])"""
    n, N = len(sizes), len(frags)
    cand = [i for i, f in enumerate(frags) if f['score'] > 12]
    if not cont and 0 not in cand:
        cand = [0] + cand
    if len(cand) < n or n == 0:
        return None
    rate = (N - (0 if not cont else 1)) / sum(sizes)              # lines per character on this page
    exp = [max(1.0, s * rate) for s in sizes]
    INF = float('inf')
    # D[k][j]: best cost with entry k starting at cand[j]
    D = [[INF] * len(cand) for _ in range(n)]
    P = [[-1] * len(cand) for _ in range(n)]
    for j, c in enumerate(cand):
        if cont or c == 0:
            D[0][j] = (0 if cont else 0) + (3 if (not cont and c) else 0) - frags[c]['score'] / 400
    for k in range(1, n):
        for j in range(k, len(cand)):
            for i in range(k - 1, j):
                if D[k - 1][i] == INF:
                    continue
                got = cand[j] - cand[i]
                c = D[k - 1][i] + (got - exp[k - 1]) ** 2 / (exp[k - 1] + 1) - frags[cand[j]]['score'] / 400
                if c < D[k][j]:
                    D[k][j], P[k][j] = c, i
    best, bj = INF, -1
    for j in range(n - 1, len(cand)):
        if D[n - 1][j] < INF:
            got = N - cand[j]
            c = D[n - 1][j] + (got - exp[-1]) ** 2 / (exp[-1] + 1)
            if c < best:
                best, bj = c, j
    if bj < 0:
        return None
    sel, j = [], bj
    for k in range(n - 1, -1, -1):
        sel.append(cand[j]); j = P[k][j]
    return best, sel[::-1]


def cut(args, page):
    im0 = load(args, page)
    if '--webp' not in args:
        w = 1200
        im0.resize((w, round(im0.height * w / im0.width)), Image.LANCZOS).save(
            os.path.join(ROOT, 'data', 'psm-scan', f'p{page:04d}.webp'), 'WEBP', quality=60, method=6)
    B = blocks_for(page)
    cont = [b for b in B if b['page'][0] < page]
    starts = [b for b in B if b['page'][0] == page]
    n = len(starts)
    def size(b):                      # printed length of an entry ~ characters of its source
        return sum(len(re.sub(r'_|\{\{|\}\}', '', r)) + (4 if t == 'X' else 0)
                   for t, r in b['lines'] if t in ('H', 'P', 'X', 'R') or t.startswith('G')) + 6
    best = None
    for skew in (False, True):      # straight scans: margin = a vertical line; skewed: a slanted one
        W, fr = segment(im0, skew)
        res = align(fr, [size(b) for b in starts], bool(cont))
        if res and (best is None or res[0] < best[0]):
            best = (res[0], W, fr, res[1])
    if best is None:
        print(f'p. {page}: fewer indented lines than entries in the sources — set boxes in scan/manual.json')
        return None
    cost, W, frags, heads = best
    heads = set(heads)
    if cost > 1.2 * max(n, 1):
        print(f'p. {page}: weak alignment (cost {cost:.1f} for {n} entries) — check the boxes')
    ents, pre = [], []
    for i, f in enumerate(frags):
        if i in heads:
            ents.append([[f]])
        elif ents:
            (ents[-1][-1].append(f) if ents[-1][-1][-1]['col'] == f['col'] else ents[-1].append([f]))
        else:
            (pre[-1].append(f) if pre and pre[-1][-1]['col'] == f['col'] else pre.append([f]))
    box = lambda groups: [(g[0]['box'][0], g[0]['box'][1], g[0]['box'][2], g[-1]['box'][3]) for g in groups]
    pairs = []
    if cont and pre:
        pairs.append((cont[0], box(pre)))
    ents = [box(e) for e in ents]
    if len(ents) == n:
        pairs += list(zip(starts, ents))
    elif len(ents) > n:
        print(f'p. {page}: {len(ents)} entries on the page, {n} in the sources — aligned to the end')
        pairs += list(zip(starts, ents[len(ents) - n:]))
    else:
        print(f'p. {page}: only {len(ents)} entries found for {n} sources — check the scan')
        return None
    k = lambda v: max(0, round(v * 1000 / W))
    out = {}
    for b, fs in pairs:
        out.setdefault(b['hw'], []).extend(f'{page}:{k(x0)},{k(y0)},{k(x1)},{k(y1)}' for x0, y0, x1, y1 in fs)
    os.makedirs(os.path.join(HERE, 'scan'), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, 'scan', f'p{page:04d}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'p. {page}: {len(out)} entries -> tools/psm/scan/p{page:04d}.json')
    return out


def apply(force):
    S = {}
    for f in sorted(glob.glob(os.path.join(HERE, 'scan', 'p*.json'))):
        for hw, segs in json.load(open(f, encoding='utf-8')).items():
            S.setdefault(hw, []).extend(segs)
    n = 0
    for f in sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt'))):
        txt = open(f, encoding='utf-8').read()
        out = []
        for block in re.split(r'\n(?==\s)', txt):
            m = re.match(r'=\s*(.+?)\s*\|', block)
            if m and m.group(1) in S and (force or '\nS ' not in block):
                block = re.sub(r'\nS [^\n]*', '', block.rstrip('\n'))
                block += '\nS ' + ';'.join(sorted(set(S[m.group(1)]), key=S[m.group(1)].index)) + '\n'
                n += 1
            out.append(block)
        open(f, 'w', encoding='utf-8').write('\n'.join(x.rstrip('\n') for x in out) + '\n')
    print(f'{n} entries got scan fragments in tools/psm/src')


def main(args):
    if '--apply' in args:
        return apply('--force' in args)
    for page in [int(x) for x in args if x.isdigit() and args[args.index(x) - 1] not in ('--offset',)]:
        cut(args, page)


if __name__ == '__main__':
    main(sys.argv[1:])
