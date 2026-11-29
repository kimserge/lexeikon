# Remaining entries: find the headword set in capitals in the full-page OCR (a sub-entry, variant or 'Ср. X'
# inside another entry, or a start whose headword the line OCR missed) and give it the fragment that contains it.
import json, glob, os, re, sys, difflib
from match import nz
from run import key
REPO = '/home/claude/lexeikon'
D = json.load(open(REPO + '/data/srz.json')); d = D['entries']
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
P = {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob('g/[0-9][0-9][0-9][0-9].json')}
K = 1000 / 1240
ref = {}; refkey = {}
for i, e in enumerate(d):
    m = re.search(r'\x0b[^\x0b]*\x0c\x12([^\x13]*)\x13', e[1])
    if m:
        for g in m.group(1).split(';'): refkey.setdefault(g, i)
WD = {}
def words(s):
    if s not in WD:
        f = 'g/%d.words.json' % s
        WD[s] = json.load(open(f)) if os.path.exists(f) else []
    return WD[s]
def caps(w):
    a = [c for c in w if c.isalpha()]
    return len(a) >= 3 and sum(c.isupper() for c in a) >= 0.7 * len(a)
def container(s, x, y):
    for b in P.get(s, []):
        if b['x0'] <= x <= b['x1'] and b['y0'] <= y <= b['y1']: return key(s, b)
new = {}; amb = 0
for i, e in enumerate(d):
    if '\x12' in e[1] or not rows[i][4].isdigit(): continue
    pg = int(rows[i][4]); n = nz(rows[i][0].split()[0]).replace(' ', '')
    if len(n) < 4: continue
    hits = []
    for s in (pg, pg - 1, pg + 1):
        W = words(s)
        for wi, w in enumerate(W):
            if not caps(w[0]): continue
            pw = W[wi - 1] if wi else None
            if pw and abs(pw[2] - w[2]) < 8 and re.sub(r'[^а-яa-z]', '', pw[0].lower()) in ('см', 'ср', 'смотри'): continue   # a cross-reference target
            t = nz(w[0])
            if abs(len(t) - len(n)) > 1 or t[:1] != n[:1]: continue
            r = difflib.SequenceMatcher(None, n, t).ratio()
            if r >= 0.9:
                k = container(s, w[1] + 2, w[2] + w[4] // 2)
                if k:
                    b = next(b for b in P[s] if key(s, b) == k)
                    atstart = w[1] - b['x0'] < 18 and w[2] - b['y0'] > 20       # at the left margin, below the block's own head
                    hits.append((r - (0 if s == pg else 0.05), k, (s, w[2] - 4) if atstart else None))
    if not hits: continue
    hits.sort(key=lambda h: -h[0]); ks = {h[1] for h in hits if h[0] >= hits[0][0] - 0.02}
    if len(ks) > 1: amb += 1; continue
    r, k, st = hits[0]
    if not st and r < 0.95: continue   # inside another entry: near-exact only
    if st: new[i] = ('split', (k, st[1]))
    elif k in refkey: new[i] = ('share', refkey[k])
    else: new[i] = ('block', k)
import collections; print('new', len(new), 'ambiguous', amb, collections.Counter(v[0] for v in new.values()))
if sys.argv[1] == 'dry':
    import random; random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    from PIL import Image
    S = random.sample(sorted(new), min(24, len(new))); o = Image.new('L', (640, 52 * len(S)), 255)
    for n2, i in enumerate(S):
        t, v = new[i]
        if t == 'split': k, y = v
        elif t == 'share': k = re.search(r'\x12([^;\x13]*)', d[v][1]).group(1); y = None
        else: k, y = v, None
        sc, bb = k.split(':'); x0, y0, x1, y1 = [int(round(int(z) / K)) for z in bb.split(',')]
        # where the word is: re-find it for display
        nn = nz(rows[i][0].split()[0]).replace(' ', ''); yy = y
        if yy is None:
            for w in words(int(sc[1:])):
                if caps(w[0]) and difflib.SequenceMatcher(None, nn, nz(w[0])).ratio() >= 0.85 and x0 <= w[1] <= x1 and y0 <= w[2] <= y1: yy = w[2] - 4; break
        yy = yy if yy is not None else y0
        print(n2, rows[i][0], t, end='; ')
        o.paste(Image.open('g/%s.png' % sc[1:]).crop((x0, yy - 4, x0 + 620, yy + 44)), (0, 52 * n2))
    o.save('/tmp/wp.png')
else:
    from run import cols
    FIRST = {1: 1012, 2: 2018, 3: 3004}
    blk = {key(s, b): (s, bi) for s in P for bi, b in enumerate(P[s])}
    allo = [(s, bi) for s in sorted(P) for bi in range(len(P[s]))]; ix = {o: n for n, o in enumerate(allo)}
    for i, (t, v) in new.items():
        if t == 'split':
            k, y = v; s, bi = blk[k]; b = P[s][bi]
            nxt = [w[2] - 4 for w in words(s) if caps(w[0]) and b['x0'] <= w[1] < b['x0'] + 45 and y + 15 < w[2] < b['y1']]
            y1 = min(nxt) if nxt else b['y1']          # stop at the next headword at the margin
            segs = [k.split(':')[0] + ':%d,%d,%d,%d' % (round(b['x0'] * K), round(y * K), round(b['x1'] * K), round(y1 * K))]
            vv = s // 1000; lab = 'Срезн. Доп.' if s >= 3848 else 'Срезн. ' + ['', 'I', 'II', 'III'][vv]
            line = '\x0b%s, Col. %s\x0c\x12%s\x13' % (lab, cols(segs, FIRST[vv]), ';'.join(segs))
        elif t == 'share':
            m = re.search(r'\x0b[^\x0b]*\x0c\x12[^\x13]*\x13', d[v][1]); line = m.group(0)
        else:
            s, bi = blk[v]; segs = [v]; n2 = ix[(s, bi)] + 1
            while n2 < len(allo) and P[allo[n2][0]][allo[n2][1]].get('cont') and allo[n2][0] - s <= 1:
                segs.append(key(allo[n2][0], P[allo[n2][0]][allo[n2][1]])); n2 += 1
            vv = s // 1000; lab = 'Срезн. Доп.' if s >= 3848 else 'Срезн. ' + ['', 'I', 'II', 'III'][vv]
            line = '\x0b%s, Col. %s\x0c\x12%s\x13' % (lab, cols(segs, FIRST[vv]), ';'.join(segs))
        tt = d[i][1].split('\n'); tt[-1] = line; d[i][1] = '\n'.join(tt)
    json.dump(D, open(REPO + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('total', sum('\x12' in e[1] for e in d))
