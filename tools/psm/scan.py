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


def segment(im):
    """Payne Smith prints entries flush left, separated by a wider gap (no hanging indent):
    a line opens an entry when the white band above it is wider than between lines of one entry.
    Columns: the emptiest vertical band in the middle of the page (the gutter is narrow)."""
    a = np.array(im) < 128
    H, W = a.shape
    body = a[int(H * .2):int(H * .85)]
    xs = np.where(body.sum(0) > body.shape[0] * .01)[0]
    L0, R0 = int(xs[0]), int(xs[-1])
    prof = np.convolve(body.sum(0), np.ones(31), 'same')
    m0, m1 = L0 + (R0 - L0) * 2 // 5, L0 + (R0 - L0) * 3 // 5
    g = m0 + int(np.argmin(prof[m0:m1]))
    cols = [(L0, g - 15), (g + 15, R0)]
    full = T.lines_of(a, cols[0][0], cols[1][1])
    top = [e for s_, e in full if e < H * .13 and e - s_ > 50]
    head = max(top) + 20 if top else 0
    frags = []
    for ci, (x0, x1) in enumerate(cols):
        ls = [(s, e) for s, e in T.lines_of(a, x0, x1) if s > head]
        while ls:                        # page number / signature at the foot
            s, e = ls[-1]
            xx = np.where(a[s:e, x0:x1].any(0))[0]
            if xx[-1] - xx[0] < (x1 - x0) * .15:
                ls.pop()
            else:
                break
        if not ls:
            continue
        gaps = [ls[k][0] - ls[k - 1][1] for k in range(1, len(ls))]
        med = float(np.median(gaps)) if gaps else 0
        for k, (s, e) in enumerate(ls):
            gp = gaps[k - 1] if k else med * 1.5     # top of a column: undecided, the count of entries decides
            frags.append({'col': ci, 's': int(s), 'e': int(e), 'score': int(1000 * gp / max(med, 1)),
                          'box': (x0 - T.PAD, int(s) - T.PAD, x1 + T.PAD, int(e) + T.PAD)})
    return W, frags


def blocks_for(page):
    out = []
    for f in sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt'))):
        out += [b for b in parse(f) if b['page'][0] <= page <= b['page'][1]]
    return out


def cut(args, page):
    im0 = load(args, page)
    if '--webp' not in args:
        w = 1200
        im0.resize((w, round(im0.height * w / im0.width)), Image.LANCZOS).save(
            os.path.join(ROOT, 'data', 'psm-scan', f'p{page:04d}.webp'), 'WEBP', quality=60, method=6)
    im = im0.resize((TARGET_W, round(im0.height * TARGET_W / im0.width)), Image.BILINEAR)
    W, frags = segment(im)
    B = blocks_for(page)
    cont = [b for b in B if b['page'][0] < page]
    starts = [b for b in B if b['page'][0] == page]
    n = len(starts)
    cand = sorted(range(len(frags)), key=lambda i: -frags[i]['score'])
    heads = set(cand[:n])
    if len(frags) > n and n and frags[cand[n]]['score'] > 1300 and frags[cand[n - 1]]['score'] - frags[cand[n]]['score'] < 150:
        print(f'p. {page}: line {cand[n]} is close to a head (score {frags[cand[n]]["score"]}) — check the sources')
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
