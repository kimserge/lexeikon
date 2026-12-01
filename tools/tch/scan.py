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
Irregular pages: boxes in tools/tch/scan/manual.json replace the automatic ones for that page.
"""
import json, os, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OFFSET = 18          # PDF page = book page + 18
DPI = 600
PAD = 14             # px at 600 dpi around a fragment
HANG = 90            # hanging indent, px at 600 dpi
THR = 300            # ink (px) in the hanging band that marks a new entry


def render(pdf, page):
    d = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-f', str(page + OFFSET), '-l', str(page + OFFSET), '-r', str(DPI), '-gray',
                    pdf, os.path.join(d, 'p')], check=True)
    f = [x for x in os.listdir(d) if x.endswith('.pgm')][0]
    return Image.open(os.path.join(d, f))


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
    on = a[:, x0:x1].sum(1) > 3
    return [(s, e + 1) for s, e in runs(on, 1) if e - s > 25]


def segment(im):
    a = np.array(im) < 128
    H, W = a.shape
    body = a[int(H * .2):int(H * .85)]
    v = body.sum(0) > body.shape[0] * .04   # margins with pencil marks stay out
    cols = sorted(runs(v, 40), key=lambda r: r[0] - r[1])[:2]      # two widest runs
    cols = sorted((int(x0), int(x1)) for x0, x1 in cols)
    full = lines_of(a, cols[0][0], cols[1][1])
    top = [e for s_, e in full if e < H * .13 and e - s_ > 50]   # thin rules/specks are not text
    head = max(top) + 20 if top else 0   # running head, page number, marks above them
    frags = []
    for x0, x1 in cols:
        ls = [(s, e) for s, e in lines_of(a, x0 + 5, x1) if s > head]
        # drop a centred signature / page number at the foot of the column
        while ls:
            s, e = ls[-1]
            xs = np.where(a[s:e, x0:x1].any(0))[0]
            if e - s < 80 and xs[-1] - xs[0] < (x1 - x0) * .15:
                ls.pop()
            else:
                break
        groups = []
        for s, e in ls:
            new = a[s:e, x0 - 5:x0 + HANG].sum() > THR
            if new or not groups:
                groups.append({'new': bool(new), 'lines': []})
            groups[-1]['lines'].append((s, e))
        for g in groups:
            y0, y1 = g['lines'][0][0], g['lines'][-1][1]
            frags.append({'new': g['new'], 'box': (x0 - PAD - 10, y0 - PAD, x1 + PAD, y1 + PAD)})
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
        w = 1200
        im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(
            os.path.join(ROOT, 'data', 'tch-scan', tag + '.webp'), 'WEBP', quality=60, method=6)
        B = blocks_for(page)
        # a continuation fragment (no hanging head) belongs to an entry begun on an earlier page
        cont = [b for b in B if b['page'][0] < page]
        starts = [b for b in B if b['page'][0] == page]
        fc = [f for f in frags if not f['new']][:1] if frags and not frags[0]['new'] else []
        fn = [f for f in frags if f['new']]
        pairs = []
        if cont and fc:
            pairs.append((cont[0], fc[0]))
        if len(fn) == len(starts):
            pairs += list(zip(starts, fn))
        elif len(fn) > len(starts):
            print(f'p. {page}: {len(fn)} entries on the page, {len(starts)} in the sources — aligned to the end')
            pairs += list(zip(starts, fn[len(fn) - len(starts):]))
        else:
            print(f'p. {page}: only {len(fn)} entries found for {len(starts)} sources — check the scan'); continue
        out = {}
        for b, f in pairs:
            x0, y0, x1, y1 = f['box']
            k = lambda v: max(0, round(v * 1000 / W))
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
