# Montages for recognition with the headword model: the first word of every candidate line
# (outdented line starts not yet used as a fragment start, on pages of still-unmatched entries); 60 per image.
import json, re, os, glob, subprocess
import seg
from PIL import Image
REPO = '/home/claude/lexeikon'
PDF = {1: '/mnt/user-data/uploads/sreznevsky_slovar_drevnerusskogo_jazyka_tom1_a-k.pdf',
       2: '/mnt/user-data/uploads/sreznevsky_slovar_drevnerusskogo_jazyka_tom2_l-p.pdf',
       3: '/mnt/user-data/uploads/sreznevsky_slovar_drevnerusskogo_jazyka_tom3_r-ja.pdf'}
d = json.load(open(REPO + '/data/srz.json'))['entries']
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
used = {}
for e in d:
    for m in re.findall(r'\x12([^\x13]*)\x13', e[1]):
        g = m.split(';')[0]; s, b = g.split(':'); used.setdefault(int(s[1:]), set()).add(round(int(b.split(',')[1]) * 1.24))
pages = set()
for i, r in enumerate(rows):
    if '\x12' not in d[i][1] and r[4].isdigit() and 1029 <= int(r[4]) <= 3996:
        for s in (int(r[4]) - 1, int(r[4]), int(r[4]) + 1):
            if os.path.exists('g/%d.png' % s): pages.add(s)
cands = []
for s in sorted(pages):
    W, H, gx, R = seg.segment('g/%d.png' % s); WD = json.load(open('g/%d.words.json' % s))
    for ci, c in enumerate(R):
        L = c['lines']
        for i in c['starts']:
            y0, y1, x = L[i][0], L[i][1], L[i][2]
            if any(abs(y0 - 8 - u) < 12 for u in used.get(s, ())): continue
            ws = [w for w in WD if y0 - 4 <= w[2] <= y1 and x - 6 <= w[1] <= x + 30]
            if not ws: continue
            w = min(ws, key=lambda w: w[1])
            if w[0][:1] in '—-–(' or w[3] < 25: continue
            cands.append((s, w[1], w[2], w[3], w[4]))
print(len(pages), 'pages', len(cands), 'words')
os.makedirs('tk/infer', exist_ok=True)
for f in glob.glob('tk/infer/*.png'): os.unlink(f)
cache = {}
def page(s):
    if s not in cache:
        v = s // 1000; pre = '/tmp/in%d' % s
        subprocess.run(['pdfimages', '-f', str(s - v * 1000), '-l', str(s - v * 1000), '-png', PDF[v], pre], check=True)
        f = sorted(glob.glob(pre + '-*.png'), key=os.path.getsize)[-1]
        cache.clear(); cache[s] = Image.open(f).convert('L')
        for g in glob.glob(pre + '-*.png'): os.unlink(g)
    return cache[s]
mp = []; per = 120
for k in range(0, len(cands), per):
    tiles = []
    for s, x, y, w, h in cands[k:k + per]:
        im = page(s); f = im.width / 1240
        tiles.append((im.crop((int((x - 4) * f), int((y - 5) * f), int((x + w + 4) * f), int((y + h + 5) * f))), (s, x, y, w, h)))
    Wm = max(t.width for t, _ in tiles) + 80; gap = 24; Hm = sum(t.height + gap for t, _ in tiles) + gap
    o = Image.new('L', (Wm, Hm), 255); yy = gap; name = 'srz_inf_%03d.png' % (k // per + 1)
    for t, (s, x, y, w, h) in tiles:
        o.paste(t, (40, yy)); mp.append(dict(img=name, ty0=yy, ty1=yy + t.height, scan=s, x=x, y=y, w=w, h=h)); yy += t.height + gap
    o.save('tk/infer/' + name)
json.dump(mp, open('tk/infer_map.json', 'w'))
print('images', len(glob.glob('tk/infer/*.png')))
