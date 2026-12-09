#!/usr/bin/env python3
"""Tchoubinof 1840 (b-tch): cut scan fragments per entry, as for Payne Smith (b-psm).

  python3 tools/tch/scan.py --pdf <Грузинско_русско_фран.pdf> 1 2 [...]   (book pages)

For each book page N (PDF page N+18):
  - renders it at 600 dpi, writes data/tch-scan/tNNNN.webp (1200 px wide, grey);
  - finds the two columns and, inside each, the entries by their hanging indent
    (a new entry has ink left of the indented continuation lines);
  - maps the fragments in reading order to the entries of tools/tch/src/pNNN.txt covering the page
    (an entry continued from the previous page takes the first fragment of column 1);
  - stores tools/tch/scan/tNNNN.json: {headword: ["tNNNN:x0,y0,x1,y1", …]},
    coordinates in thousandths of the page width (the b-psm convention).
build.py appends the fragments to the page line of each card: \\x0bp. 2\\x0c\\x12t0002:…;t0002:…\\x13.
If the page holds more entries than the sources (pilot: page 1 = introduction to ა), the sources are
aligned to the end of the page; a mismatch is reported, nothing is guessed silently.
Run-in entries (`S inline` in the source, printed without a hanging head) share the fragment
of the preceding entry. Irregular pages: boxes in tools/tch/scan/manual.json replace the automatic ones for that page.
"""
import json, os, re, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OFFSET = 18          # PDF page = book page + 18
DPI = 600
PAD = 14             # px at 600 dpi around a fragment
HANG = 90            # hanging indent, px at 600 dpi
THR = 800            # ink (px) in the hanging band that marks a new entry (specks and marks stay below)


def render(pdf, page):
    d = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-f', str(page + OFFSET), '-l', str(page + OFFSET), '-r', str(DPI), '-gray',
                    pdf, os.path.join(d, 'p')], check=True)
    f = [x for x in os.listdir(d) if x.endswith('.pgm')][0]
    im = Image.open(os.path.join(d, f))
    im.load()
    shutil.rmtree(d, ignore_errors=True)    # do not leave a 30 MB render behind per page
    return im


def runs(mask, gap):
    xs = np.where(mask)[0]
    if not len(xs):
        return []
    out, s, p = [], xs[0], xs[0]
    for x in xs[1:]:
        if x - p > gap:
            out.append((s, p)); s = x
        p = x
    return out + [(s, p)]


def lines_of(a, x0, x1):
    prof = a[:, x0:x1].sum(1)
    ls = [(s, e + 1) for s, e in runs(prof > 3, 1) if e - s > 25]
    if not ls:
        return ls
    med = min(float(np.median([e - s for s, e in ls])), 135.)   # pages with tight leading: most runs hold 2 lines
    out = []
    def split(s, e):   # touching lines (descenders on ascenders): cut at the thinnest row
        if e - s < 1.45 * med:
            out.append((s, e)); return
        m0, m1 = s + int(.6 * med), e - int(.6 * med)
        k = m0 + int(np.argmin(prof[m0:m1])) if m1 > m0 else (s + e) // 2
        split(s, k); split(k, e)
    for s, e in ls:
        split(s, e)
    return out


def segment(im):
    a = np.array(im) < 128
    H, W = a.shape
    body = a[int(H * .2):int(H * .85)]
    v = body.sum(0) > body.shape[0] * .04   # margins with pencil marks stay out
    cols = sorted(runs(v, 40), key=lambda r: r[0] - r[1])[:2]      # two widest runs
    if len(cols) < 2:   # a title across both columns (p. 693): look lower down
        body = a[int(H * .6):int(H * .9)]
        v = body.sum(0) > body.shape[0] * .04
        cols = sorted(runs(v, 40), key=lambda r: r[0] - r[1])[:2]
    cols = sorted((int(x0), int(x1)) for x0, x1 in cols)
    full = lines_of(a, cols[0][0], cols[1][1])
    top = [(s_, e) for s_, e in full if e < H * .13 and e - s_ > 50]   # thin rules/specks are not text
    head = 0
    for s_, e in top:      # the running head is the first band (with a speck close above it); text may start high (p. 90, 124)
        if head and s_ - (head - 20) > 20: break
        head = e + 20
    frags = []
    for ci, (x0, x1) in enumerate(cols):
        lo = max(cols[ci - 1][1] + 25 if ci else 0, x0 - 140)   # look left for hanging heads, not into the other column
        ls = [(s, e) for s, e in lines_of(a, x0 + 5, x1) if s > head]
        while ls:   # drop a centred signature / page number at the foot of the column
            s, e = ls[-1]
            xs = np.where(a[s:e, x0:x1].any(0))[0]
            if e - s < 130 and xs[-1] - xs[0] < (x1 - x0) * .15:   # page number, signature «1*»
                ls.pop()
            else:
                break
        if not ls:
            continue
        # left edge of each line (ignoring specks), then the slanted line of the heads:
        # heads and indented lines lie on two parallel lines HANG px apart (scans can be skewed)
        L, Y = [], []
        for s, e in ls:
            prof = np.convolve(a[s:e, lo:x1].sum(0), np.ones(25), 'same')   # thin pencil marks do not count
            xs = np.where(prof > 120)[0]
            L.append(lo + xs[0] if len(xs) else x0); Y.append((s + e) / 2)
        L, Y = np.array(L, float), np.array(Y, float)
        best = None
        for sl in np.linspace(-.03, .03, 121):
            r = L - sl * Y
            for q in np.unique(np.round(r)):
                cost = np.minimum(np.abs(r - q), np.abs(r - q - HANG - 5)).clip(0, 60).sum()
                if best is None or cost < best[0]:
                    best = (cost, sl, q)
        _, sl, q = best
        xl = int(min(q + sl * ls[0][0], q + sl * ls[-1][1]))
        for (s, e), y in zip(ls, Y):
            hx = int(q + sl * y)
            frags.append({'col': ci, 's': int(s), 'e': int(e), 'score': int(a[s:e, hx - 15:hx + 65].sum()),
                          'box': (xl - PAD - 10, int(s) - PAD, x1 + PAD, int(e) + PAD)})
    return W, frags


def blocks_for(page):
    sys.path.insert(0, os.path.dirname(__file__))
    from build import parse
    out = []
    for f in sorted(os.listdir(os.path.join(os.path.dirname(__file__), 'src'))):
        for b in parse(os.path.join(os.path.dirname(__file__), 'src', f)):
            a, c = b['page']
            if a <= page <= c:
                out.append(b)
    return out


def main(argv):
    pdf = argv[argv.index('--pdf') + 1]
    pages = [int(x) for x in argv if x.isdigit()]
    os.makedirs(os.path.join(ROOT, 'data', 'tch-scan'), exist_ok=True)
    os.makedirs(os.path.join(os.path.dirname(__file__), 'scan'), exist_ok=True)
    for page in pages:
        im = render(pdf, page)
        W, frags = segment(im)
        tag = f't{page:04d}'
        # lines wrongly taken for heads (pencil marks in the margin): manual.json "#tNNNN": {"nohead": [y, …]} (600 dpi);
        # "skip": lines that belong to no entry (section titles across both columns)
        mj = os.path.join(os.path.dirname(__file__), 'scan', 'manual.json')
        mm = json.load(open(mj)).get('#' + tag, {}) if os.path.exists(mj) else {}
        nohead, mhead = mm.get('nohead', []), mm.get('head', [])
        hit = lambda f, ys: any(abs(f['s'] - (y[1] if isinstance(y, list) else y)) < 40 and
                                (not isinstance(y, list) or y[0] == f['col']) for y in ys)   # y or [column, y]
        frags = [f for f in frags if not hit(f, mm.get('skip', []))]   # titles etc.: belong to no entry
        for f in frags:
            if hit(f, nohead):
                f['score'] = 0
            if hit(f, mhead):
                f['score'] = 10 ** 6
        w = 1200
        im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(
            os.path.join(ROOT, 'data', 'tch-scan', tag + '.webp'), 'WEBP', quality=60, method=6)
        B = blocks_for(page)
        cont = [b for b in B if b['page'][0] < page]
        inline = lambda b: ('S', 'inline') in b['lines']   # printed without hanging head (run-in entry)
        starts = [b for b in B if b['page'][0] == page and not inline(b)]
        # the sources say how many entries begin on the page: the lines with the strongest hanging
        # heads are taken as their first lines (robust against specks, marks and faint heads)
        n = len(starts)
        cand = sorted(range(len(frags)), key=lambda i: -frags[i]['score'])
        heads = set(i for i in cand[:n] if frags[i]['score'] > THR // 2)
        if len(frags) > n and frags[cand[n]]['score'] > THR and n:
            print(f'p. {page}: line {cand[n]} also looks like a head (score {frags[cand[n]]["score"]}) — check the sources')
        ents, pre = [], []
        for i, f in enumerate(frags):
            if i in heads:
                ents.append([[f]])
            else:
                tgt = ents[-1] if ents else None
                if tgt is None:
                    pre.append(f); continue
                last = tgt[-1][-1]
                if last['col'] == f['col']:
                    tgt[-1].append(f)
                else:
                    tgt.append([f])
        def boxes(groups):   # one box per column piece
            out = []
            for g in groups:
                x0, _, x1, _ = g[0]['box']
                out.append({'box': (x0, g[0]['box'][1], x1, g[-1]['box'][3])})
            return out
        pre_g = []
        for f in pre:
            if pre_g and pre_g[-1][-1]['col'] == f['col']:
                pre_g[-1].append(f)
            else:
                pre_g.append([f])
        ents = [boxes(e) for e in ents]
        pre = boxes(pre_g)
        pairs = []
        if cont and pre:
            pairs.append((cont[0], pre))
        if len(ents) == len(starts):
            pairs += list(zip(starts, ents))
        elif len(ents) > len(starts):
            print(f'p. {page}: {len(ents)} entries on the page, {len(starts)} in the sources — aligned to the end')
            pairs += list(zip(starts, ents[len(ents) - len(starts):]))
        else:
            print(f'p. {page}: only {len(ents)} entries found for {len(starts)} sources — check the scan'); continue
        # a run-in entry shares the fragment of the entry it is printed in
        allp = [b for b in B if b['page'][0] == page]
        for j, b in enumerate(allp):
            if inline(b) and j:
                prev = allp[j - 1]
                for pb, fs in list(pairs):
                    if pb is prev:
                        pairs.append((b, fs))
        out = {}
        k = lambda v: max(0, round(v * 1000 / W))
        for b, fs in pairs:
            for f in fs:
                x0, y0, x1, y1 = f['box']
                out.setdefault(b['hw'], []).append(f'{tag}:{k(x0)},{k(y0)},{k(x1)},{k(y1)}')
        man = os.path.join(os.path.dirname(__file__), 'scan', 'manual.json')
        if os.path.exists(man):   # hand-set boxes win: {"3.ა": ["t0001:…"]}, used for irregular pages
            for hw, segs in json.load(open(man, encoding='utf-8')).items():
                mine = [x for x in segs if x.startswith(tag + ':')]
                if mine:
                    out[hw] = mine + [x for x in out.get(hw, []) if not x.startswith(tag + ':')]
        json.dump(out, open(os.path.join(os.path.dirname(__file__), 'scan', tag + '.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        print(f'p. {page}: {len(out)} entries -> data/tch-scan/{tag}.webp, tools/tch/scan/{tag}.json')


if __name__ == '__main__':
    main(sys.argv[1:])
