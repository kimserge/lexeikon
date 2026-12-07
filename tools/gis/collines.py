#!/usr/bin/env python3
"""Уточнить в проекте ColLexEikôn dict-check, на какой напечатанной строке скана стоит каждая строка проверки.

python3 tools/gis/collines.py COLLEXEIKON_DIR [-n] [--lines]
По умолчанию рамка = фрагмент статьи из распознавания LexEikôn (tools/gis/scan); --lines — отдельная строка по OCR.
Фрагмент статьи на скане (tools/gis/scan) делится на напечатанные строки по проекции чернил; латинский текст
каждой строки читается tesseract. Строка проверки ставится на ту напечатанную строку, с которой совпадает её
латинская часть (с учётом переноса «As-/syria»); строка H без латиницы — на первую строку статьи.
Пишет ys/lh в projects/dict-check/layout.json (x0/x1 не трогает).
"""
import json, os, re, sys
import numpy as np, pytesseract
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '..', '..'))
col = sys.argv[1]; dry = '-n' in sys.argv; FRAG = '--lines' not in sys.argv; P = os.path.join(col, 'projects/dict-check'); S = 1.2
refs = json.load(open(P + '/refs.json')); lay = json.load(open(P + '/layout.json'))
rows = []; pg = c = None
for t in open(P + '/text.txt', encoding='utf-8').read().split('\n'):
    if t.startswith('@page '): pg = t.split()[1]
    elif t.startswith('@col '): c = t[5:]
    elif t and not t.startswith(('@', '#')): rows.append((pg, c, t))
assert len(rows) == len(refs), (len(rows), len(refs))
IM, OCR = {}, {}
def img(p):
    if p not in IM: IM[p] = np.array(Image.open(os.path.join(P, p)).convert('L'))
    return IM[p]
def plines(a, x0, y0, x1, y1):
    """напечатанные строки внутри фрагмента: [(yc, h)] по проекции чернил"""
    seg = a[y0:y1, x0:x1] < 150; pr = seg.sum(1); on = pr > max(2, .01 * (x1 - x0)); runs = []; s = None
    for y, v in enumerate(list(on) + [False]):
        if v and s is None: s = y
        if not v and s is not None: runs.append([s, y]); s = None
    # огласовки и точки над/под строкой — к ближайшей строке
    M = [r for r in runs if r[1] - r[0] >= 12] or runs; out = []
    for r in M:
        if out and r[0] - out[-1][1] < 6: out[-1][1] = r[1]
        else: out.append(r)
    for r in runs:
        if r[1] - r[0] < 12 and out:
            best = min(out, key=lambda q: abs((q[0] + q[1]) / 2 - (r[0] + r[1]) / 2)); best[0] = min(best[0], r[0]); best[1] = max(best[1], r[1])
    # две строки, слипшиеся из-за огласовок, — разделить по обычной высоте строки
    hs = sorted(q[1] - q[0] for q in out); med = hs[len(hs) // 2] if hs else 0; res = []
    for q in out:
        h = q[1] - q[0]; n = round(h / med) if med and h > 1.6 * med else 1
        for j in range(n): res.append(((q[0] + h * (j + .5) / n) + y0, h / n))
    return res
def ocr(p, x0, y0, x1, y1):
    k = (p, x0, y0, x1, y1)
    if k not in OCR:
        cr = Image.fromarray(img(p)[max(0, y0 - 2):y1 + 2, x0:x1]).resize(((x1 - x0) * 2, (y1 - y0 + 4) * 2))
        OCR[k] = pytesseract.image_to_string(cr, lang='eng', config='--psm 7').strip()
    return OCR[k]
lat = lambda s: re.sub(r'[^a-zæœ]+', '', s.lower().replace('-\n', '').replace('œ', 'oe').replace('æ', 'ae'))
def tri(s): return {s[i:i + 3] for i in range(max(0, len(s) - 2))}
changed = 0
for (pg, c, t), r in zip(rows, refs):
    p, ln, pre = r['ref'].split(':'); key = f'{pg}|{c}'; L = lay.get(key)
    if not L: continue
    sc = json.load(open(f'{R}/tools/gis/scan/g{int(p):04d}.json')); hw = re.sub(r" \(\d+\)'*$|'+$", '', c)
    fr = sc.get(f'{hw}|{int(p)}')
    if not fr: continue
    fp, cc = fr[0].split(':'); x0, y0, x1, y1 = [round(int(v) * S) for v in cc.split(',')]
    if FRAG:   # область скана — фрагмент статьи из распознавания LexEikôn (tools/gis/scan), целиком
        yc, lh = (y0 + y1) / 2, (y1 - y0) + 8
        if L['ys'] != [round(yc)] or L.get('lh') != lh: changed += 1
        L['ys'] = [round(yc)]; L['lh'] = lh; continue
    a = img(pg); PL = plines(a, x0, y0, x1, y1)
    if not PL: continue
    want = lat(re.sub(r'[܀-ݏ̀-ͯ]+|\(\?\)', ' ', t))
    if pre == 'H' and len(want) < 3: i = 0
    elif len(want) >= 3:
        T = [lat(ocr(pg, x0, int(yc - h / 2), x1, int(yc + h / 2))) for yc, h in PL]; W = tri(want); best, i = -1, 0
        for k in range(len(PL)):
            for span in (1, 2):
                s2 = ''.join(T[k:k + span]); sc2 = len(W & tri(s2)) / max(1, len(W)) - .02 * span
                if sc2 > best + 1e-9: best, i = sc2, k
    else:
        # нет латиницы: прежняя оценка, привязанная к ближайшей напечатанной строке
        y = L['ys'][0]; i = min(range(len(PL)), key=lambda k: abs(PL[k][0] - y))
    yc, h = PL[i]; lh = max(30, round(h + 6))
    if L['ys'] != [round(yc)] or L.get('lh') != lh: changed += 1
    L['ys'] = [round(yc)]; L['lh'] = lh
print('изменено', changed, 'из', len(rows))
if not dry: json.dump(lay, open(P + '/layout.json', 'w'), ensure_ascii=False, indent=1)
