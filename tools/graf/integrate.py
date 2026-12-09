"""Graf: build data/graf.json (pp. 1–3 kept from the earlier session + graf_work pages) and data/graf-scan"""
import json, sys, re, os
sys.path.insert(0, '/home/claude/graf_tools')
from seg import page, render
import conv
from PIL import Image
R = '/home/claude/lexeikon'
N = int(sys.argv[1])
orig = json.load(open('/home/claude/graf_orig.json', encoding='utf-8'))
old = [e for e in orig['entries'] if int(re.search(r'p\. (\d+)', e[1]).group(1)) <= 3]
# scan segments for pp. 1–3 (entries in page order)
k = 0
for P in (1, 2, 3):
    text, notes, W, H = page(P)
    starts = [l for l in text if l['start']]
    on = [e for e in old if re.search(r'p\. (\d+)', e[1]).group(1) == str(P)]
    assert len(starts) >= len(on), (P, len(starts), len(on))
    bottom = (starts[len(on)]['y0'] - 8) if len(starts) > len(on) else text[-1]['y1'] + 8
    starts = starts[:len(on)]
    x0 = min(l['x0'] for l in text) - 10; x1 = max(l['x1'] for l in text) + 10
    ys = [l['y0'] - 8 for l in starts] + [bottom]
    f = lambda v: round(v * 1000 / W)
    for i, e in enumerate(on):
        e[1] = re.sub(r'\x12[^\x13]*\x13', '', e[1]) + f'\x12f{P:03d}:{f(x0)},{f(ys[i])},{f(x1)},{f(ys[i+1])}\x13'
new = conv.build(list(range(4, N + 1)))
D = dict(orig); D['entries'] = old + new
open(f'{R}/data/graf.json', 'w', encoding='utf-8').write(json.dumps(D, ensure_ascii=False, separators=(',', ':')))
os.makedirs(f'{R}/data/graf-scan', exist_ok=True)
for P in range(1, N + 1):
    out = f'{R}/data/graf-scan/f{P:03d}.webp'
    if not os.path.exists(out):
        im = render(P).convert('L'); im = im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS)
        im.save(out, 'WEBP', quality=60)
print(len(D['entries']), 'entries; last', D['entries'][-1][0])
