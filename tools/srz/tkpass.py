# Headwords read by the Transkribus model "Sreznevsky headwords v1" (PAGE XML export of the infer montages):
# a remaining entry whose headword was read at a line start gets a fragment from that line.
import json, glob, os, re, sys, difflib, collections
import xml.etree.ElementTree as ET
from match import nz
from run import key, cols
REPO = '/home/claude/lexeikon'; K = 1000 / 1240; FIRST = {1: 1012, 2: 2018, 3: 3004}
D = json.load(open(REPO + '/data/srz.json')); d = D['entries']
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
P = {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob('g/[0-9][0-9][0-9][0-9].json')}
mp = json.load(open('tk/infer_map.json'))
ns = {'p': 'http://schema.primaresearch.org/PAGE/gts/pagecontent/2013-07-15'}
read = {}
for f in glob.glob(sys.argv[2] + '/**/page/*.xml', recursive=True):
    img = re.sub(r'^\d+_', '', os.path.basename(f))[:-4] + '.png'
    root = ET.parse(f).getroot(); tag = root.tag.split('}')[0] + '}'
    for tl in root.iter(tag + 'TextLine'):
        pts = [tuple(map(int, p.split(','))) for p in tl.find(tag + 'Coords').get('points').split()]
        yc = sum(p[1] for p in pts) / len(pts)
        u = tl.find(tag + 'TextEquiv/' + tag + 'Unicode')
        if u is not None and u.text: read.setdefault(img, []).append((yc, u.text.strip()))
tiles = []
for m in mp:
    t = [s for y, s in read.get(m['img'], []) if m['ty0'] - 6 <= y <= m['ty1'] + 6]
    if t: tiles.append((m, ' '.join(t)))
print('tiles read', len(tiles), 'of', len(mp))
done = {i for i, e in enumerate(d) if '\x12' in e[1]}
byp = collections.defaultdict(list)
for i, r in enumerate(rows):
    if i not in done and r[4].isdigit(): byp[int(r[4])].append(i)
WD = {}
def words(s):
    if s not in WD: WD[s] = json.load(open('g/%d.words.json' % s))
    return WD[s]
def caps(w):
    a = [c for c in w if c.isalpha()]; return len(a) >= 3 and sum(c.isupper() for c in a) >= 0.7 * len(a)
best = {}
for m, t in tiles:
    tt = nz(re.sub(r'[,.;:=]+$', '', t.split()[0])).replace(' ', '')
    if len(tt) < 3: continue
    c = []
    for s in (m['scan'], m['scan'] - 1, m['scan'] + 1):
        for i in byp.get(s, []):
            n = nz(rows[i][0].split()[0]).replace(' ', '')
            r = difflib.SequenceMatcher(None, n, tt).ratio() - (0 if s == m['scan'] else 0.03)
            if r >= 0.85: c.append((r, i))
    if not c: continue
    c.sort(reverse=True)
    if len(c) > 1 and c[1][0] >= c[0][0] - 0.02 and rows[c[1][1]][0] != rows[c[0][1]][0]: continue   # ambiguous
    r, i = c[0]
    if i not in best or r > best[i][0]: best[i] = (r, m, t)
new = {}
for i, (r, m, t) in best.items():
    s = m['scan']; x, y = m['x'], m['y']
    for b in P.get(s, []):
        if b['x0'] <= x + 2 <= b['x1'] and b['y0'] - 6 <= y <= b['y1']:
            nxt = [w[2] - 4 for w in words(s) if caps(w[0]) and b['x0'] <= w[1] < b['x0'] + 18 and y + 15 < w[2] < b['y1']]
            y1 = min(nxt) if nxt else b['y1']
            segs = ['s%d:%d,%d,%d,%d' % (s, round(b['x0'] * K), round((y - 4) * K), round(b['x1'] * K), round(y1 * K))]
            new[i] = (segs, r, t); break
print('new', len(new))
if sys.argv[1] == 'dry':
    import random; from PIL import Image; random.seed(3)
    S = random.sample(sorted(new), min(24, len(new))); o = Image.new('L', (640, 46 * len(S)), 255)
    for n2, i in enumerate(S):
        segs, r, t = new[i]; sc, bb = segs[0].split(':'); x0, y0, x1, y1 = [int(round(int(z) / K)) for z in bb.split(',')]
        print(n2, rows[i][0], '<', t, round(r, 2), end='; ')
        o.paste(Image.open('g/%s.png' % sc[1:]).crop((x0, y0, x0 + 620, y0 + 42)), (0, 46 * n2))
    o.save('/tmp/tkp.png')
else:
    for i, (segs, r, t) in new.items():
        s = int(segs[0][1:5]); v = s // 1000; lab = 'Срезн. Доп.' if s >= 3848 else 'Срезн. ' + ['', 'I', 'II', 'III'][v]
        line = '\x0b%s, Col. %s\x0c\x12%s\x13' % (lab, cols(segs, FIRST[v]), ';'.join(segs))
        tt = d[i][1].split('\n'); tt[-1] = line; d[i][1] = '\n'.join(tt)
    json.dump(D, open(REPO + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('total', sum('\x12' in e[1] for e in d))
