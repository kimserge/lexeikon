# Training data for a Transkribus (PyLaia) headword model: crop of the first headword word of matched entries,
# labelled with the index spelling; 50 crops per montage page + PAGE XML (lines with coords, baseline, text).
import json, re, os, glob, random, subprocess, difflib, zipfile
from PIL import Image
from match import nz
REPO = '/home/claude/lexeikon'
PDF = {1: '/mnt/user-data/uploads/sreznevsky_slovar_drevnerusskogo_jazyka_tom1_a-k.pdf',
       2: '/mnt/user-data/uploads/sreznevsky_slovar_drevnerusskogo_jazyka_tom2_l-p.pdf',
       3: '/mnt/user-data/uploads/sreznevsky_slovar_drevnerusskogo_jazyka_tom3_r-ja.pdf'}
d = json.load(open(REPO + '/data/srz.json'))['entries']
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
K = 1240 / 1000
samples = []
for i, e in enumerate(d):
    m = re.search(r'\x12([^;\x13]*)', e[1]); hw = rows[i][0]
    if not m or ' ' in hw or len(hw) < 3: continue
    s, b = m.group(1).split(':'); s = int(s[1:]); x0, y0, x1, y1 = [int(v) * K for v in b.split(',')]
    wf = 'g/%d.words.json' % s
    if not os.path.exists(wf): continue
    W = [w for w in json.load(open(wf)) if y0 - 2 <= w[2] <= y0 + 30 and x0 - 4 <= w[1] <= x0 + 40]
    if not W: continue
    w = min(W, key=lambda w: w[1])
    t = re.sub(r'[,.;:=]+$', '', w[0])
    if difflib.SequenceMatcher(None, nz(hw).replace(' ', ''), nz(t)).ratio() < 0.45: continue
    if not (0.45 < w[3] / (len(hw) * 14) < 2.2): continue           # box width plausible for the word length
    samples.append((s, w[1], w[2], w[3], w[4], hw))
print('samples', len(samples))
random.seed(7); random.shuffle(samples); samples = samples[:4000]
samples.sort()
os.makedirs('tk/train/page', exist_ok=True)
for f in glob.glob('tk/train/*.png') + glob.glob('tk/train/page/*.xml'): os.unlink(f)
cache = {}
def page(s):
    if s not in cache:
        v = s // 1000; pre = '/tmp/tr%d' % s
        subprocess.run(['pdfimages', '-f', str(s - v * 1000), '-l', str(s - v * 1000), '-png', PDF[v], pre], check=True)
        f = sorted(glob.glob(pre + '-*.png'), key=os.path.getsize)[-1]
        cache.clear(); cache[s] = Image.open(f).convert('L')
        for g in glob.glob(pre + '-*.png'): os.unlink(g)
    return cache[s]
def esc(t): return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
per = 50
for k in range(0, len(samples), per):
    tiles = []
    for s, x, y, w, h, hw in samples[k:k + per]:
        im = page(s); f = im.width / 1240
        tiles.append((im.crop((int((x - 4) * f), int((y - 5) * f), int((x + w + 4) * f), int((y + h + 5) * f))), hw))
    Wm = max(t.width for t, _ in tiles) + 80; gap = 24
    Hm = sum(t.height + gap for t, _ in tiles) + gap
    o = Image.new('L', (Wm, Hm), 255); yy = gap; L = []
    for n, (t, hw) in enumerate(tiles):
        o.paste(t, (40, yy)); x0, y0, x1, y1 = 40, yy, 40 + t.width, yy + t.height
        bl = y0 + int(t.height * 0.78)
        L.append('<TextLine id="l%d"><Coords points="%d,%d %d,%d %d,%d %d,%d"/><Baseline points="%d,%d %d,%d"/>'
                 '<TextEquiv><Unicode>%s</Unicode></TextEquiv></TextLine>' % (n, x0, y0, x1, y0, x1, y1, x0, y1, x0, bl, x1, bl, esc(hw)))
        yy += t.height + gap
    name = 'srz_hw_%03d' % (k // per + 1); o.save('tk/train/%s.png' % name)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<PcGts xmlns="http://schema.primaresearch.org/PAGE/gts/pagecontent/2013-07-15">'
           '<Metadata><Creator>lexeikon</Creator><Created>2026-11-29T00:00:00</Created><LastChange>2026-11-29T00:00:00</LastChange></Metadata>'
           '<Page imageFilename="%s.png" imageWidth="%d" imageHeight="%d"><TextRegion id="r1"><Coords points="0,0 %d,0 %d,%d 0,%d"/>%s'
           '</TextRegion></Page></PcGts>' % (name, Wm, Hm, Wm, Wm, Hm, Hm, ''.join(L)))
    open('tk/train/page/%s.xml' % name, 'w').write(xml)
z = zipfile.ZipFile('tk/srz_headwords_train.zip', 'w', zipfile.ZIP_DEFLATED)
for f in sorted(glob.glob('tk/train/*.png')): z.write(f, os.path.basename(f))
for f in sorted(glob.glob('tk/train/page/*.xml')): z.write(f, 'page/' + os.path.basename(f))
z.close()
print('pages', len(glob.glob('tk/train/*.png')), 'zip MB', round(os.path.getsize('tk/srz_headwords_train.zip') / 1e6, 1))
