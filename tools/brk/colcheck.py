#!/usr/bin/env python3
"""Выгрузить из Брокельмана (tools/brk/src) строки с ⟨?⟩ в проект ColLexEikôn для сверки со сканом.

python3 tools/brk/colcheck.py COLLEXEIKON_DIR [ID]      (ID по умолчанию dict-check-brk)

Каждая строка источника с текстом (H, W, P, E, G, N, V) — одна строка проекта; колонка — словарная статья
(если статья в книге на двух колонках или страницах — «статья (2)» …). Фото — фрагмент скана из S-строки.
refs.json хранит адрес строки источника (стр.:номер строки:метка) и исходный текст — для colapply.py.
"""
import re, glob, json, os, shutil, sys
import numpy as np, pytesseract
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '..', '..'))
_a = [x for x in sys.argv[1:] if not x.startswith('--')]; COL = _a[0]; PID = _a[1] if len(_a) > 1 else 'dict-check-brk'
P = os.path.join(COL, 'projects', PID); os.makedirs(P + '/img', exist_ok=True)
S = 1.2                       # thousandths of page width → px of the 1200-px scan
TAGS = ('H', 'W', 'P', 'V', 'E', 'G', 'N')
ONLY = '⟨?⟩'
out = ['# ColLexEikôn — проверка словарей: Brockelmann, Lexicon Syriacum (2-е изд., 1928)',
       '# Только строки с ⟨?⟩ — нечитаемое место или неуверенное чтение (слово⟨?⟩); колонка — словарная статья.',
       '# Правка: вписать прочитанное вместо ⟨?⟩ (или убрать ⟨?⟩ после верного слова), ✓ · ? — сомнение остаётся (с примечанием)',
       '@title Проверка словарей — Brockelmann', '@lang syr', '@dir ltr', '@blk off']
lay, refs, pages, seen = {}, [], set(), set()

IM, OCR = {}, {}
PITCH = 28
def img(pg):
    if pg not in IM: IM[pg] = np.array(Image.open(f'{R}/data/brk-scan/{pg}.webp').convert('L'))
    return IM[pg]
def plines(a, x0, y0, x1, y1):
    """напечатанные строки внутри фрагмента: [(yc, h)] по проекции чернил"""
    seg = a[y0:y1, x0:x1] < 150; pr = seg.sum(1); on = pr > max(2, .01 * (x1 - x0)); runs = []; s = None
    for y, v in enumerate(list(on) + [False]):
        if v and s is None: s = y
        if not v and s is not None: runs.append([s, y]); s = None
    M = [r for r in runs if r[1] - r[0] >= 10] or runs; out = []
    for r in M:
        if out and r[0] - out[-1][1] < 4: out[-1][1] = r[1]
        else: out.append(r)
    for r in runs:
        if r[1] - r[0] < 10 and out:
            b = min(out, key=lambda q: abs((q[0] + q[1]) / 2 - (r[0] + r[1]) / 2)); b[0] = min(b[0], r[0]); b[1] = max(b[1], r[1])
    med = PITCH; res = []   # шаг строки скана Брокельмана (1200 px) постоянный
    for q in out:
        h = q[1] - q[0]; n = round(h / med) if med and h > 1.6 * med else 1
        for j in range(n): res.append(((q[0] + h * (j + .5) / n) + y0, h / n))
    return res
def ocr(pg, x0, y0, x1, y1):
    k = (pg, x0, y0, x1, y1)
    if k not in OCR:
        cr = Image.fromarray(img(pg)[max(0, y0 - 2):y1 + 2, x0:x1]).resize(((x1 - x0) * 2, (y1 - y0 + 4) * 2))
        OCR[k] = pytesseract.image_to_string(cr, lang='eng', config='--psm 7').strip()
    return OCR[k]
lat = lambda s: re.sub(r'[^a-z0-9]+', '', s.lower())
tri = lambda s: {s[i:i + 3] for i in range(max(0, len(s) - 2))}
def locate(pg, box, pre, txt, est):
    """на какой напечатанной строке фрагмента стоит строка источника: латиница по OCR, иначе оценка"""
    x0, y0, x1, y1 = box; PL = plines(img(pg), x0, y0, x1, y1)
    if not PL: return est, 40
    want = lat(re.sub(r'[\u0700-\u074F\u0300-\u036F\u0590-\u05FF]+|⟨\?⟩', ' ', txt))
    if pre in ('H', 'W') or len(want) < 3: i = 0 if pre in ('H', 'W') else min(range(len(PL)), key=lambda k: abs(PL[k][0] - est))
    else:
        # строка источника начинается на своей напечатанной строке: сравнивается её начало (первые ~25 знаков латиницы)
        T = [lat(ocr(pg, x0, int(yc - h / 2), x1, int(yc + h / 2))) for yc, h in PL]; W = tri(want[:25]); best, i = -1, 0
        for k in range(len(PL)):
            a1 = len(W & tri(T[k])) / max(1, len(W)); a2 = .9 * len(W & tri(T[k] + ''.join(T[k + 1:k + 2]))) / max(1, len(W))
            sc = max(a1, a2)
            if sc > best + 1e-9: best, i = sc, k
    return round(PL[i][0]), max(30, round(PL[i][1] + 6))
def pnum(f): return int(re.search(r'p(\d+)\.txt$', f).group(1))
for f in sorted(glob.glob(f'{R}/tools/brk/src/p*.txt'), key=pnum):
    p = pnum(f); L = open(f, encoding='utf-8').read().split('\n'); i = 0
    while i < len(L):
        if not L[i].startswith('= '): i += 1; continue
        hw = L[i][2:].split(' | ')[0].strip(); j = i + 1; body, frs = [], []
        while j < len(L) and not L[j].startswith('= '):
            t = L[j]
            if t.startswith('S '):
                for fr in t[2:].split(';'):
                    pg, c = fr.strip().split(':'); frs.append((pg, list(map(int, c.split(',')))))
            elif t[:1] in TAGS and (len(t) > 1 and (t[1] == ' ' or t[1] == '#')):
                pre, _, txt = t.partition(' ')
                if txt.strip(): body.append((j + 1, pre, txt))
            j += 1
        i = j
        if not body or not frs: continue
        # строки — по фрагментам пропорционально их высоте
        H = [max(1, c[3] - c[1]) for _, c in frs]; tot = sum(H); n = len(body); k = 0
        for fi, ((pg, c), h) in enumerate(zip(frs, H)):
            m = n - k if fi == len(frs) - 1 else max(1 if k < n else 0, round(n * h / tot))
            m = min(m, n - k)
            if m <= 0: continue
            part = body[k:k + m]; k += m
            x0, y0, x1, y1 = c; lh = (y1 - y0) / len(part)
            keep = [(q, b) for q, b in enumerate(part) if ONLY in b[2]]   # только строки с ⟨?⟩ — нечитаемое / неуверенное место
            if not keep: continue
            col = hw + (f' ({fi + 1})' if len(frs) > 1 else '')
            while (pg, col) in seen: col += "'"
            seen.add((pg, col)); pages.add(pg)
            out += ['', f'@page img/{pg}.webp', f'@folio Brk. p. {int(pg[1:])}', f'@col {col}']
            for q, (ln, pre, txt) in keep:
                out.append(txt); refs.append({'ref': f'{p}:{ln}:{pre}', 'o': txt})
            box = (round(x0 * S), round(y0 * S), round(x1 * S), round(y1 * S))
            # область скана — фрагмент статьи из распознавания LexEikôn (S-строка), целиком; --lines — отдельная строка по OCR
            Y = [locate(pg, box, b[1], b[2], (y0 + lh * (q + .5)) * S) for q, b in keep] if '--lines' in sys.argv else [(round((box[1] + box[3]) / 2), box[3] - box[1] + 8)] * len(keep)
            lay[f'img/{pg}.webp|{col}'] = {'x0': round(x0 * S) - 6, 'x1': round(x1 * S) + 6, 'ys': [y for y, _ in Y], 'lh': max(h for _, h in Y)}
open(P + '/text.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
json.dump(lay, open(P + '/layout.json', 'w'), ensure_ascii=False, indent=1)
json.dump(refs, open(P + '/refs.json', 'w'), ensure_ascii=False, indent=0)
for pg in sorted(pages): shutil.copy(f'{R}/data/brk-scan/{pg}.webp', f'{P}/img/{pg}.webp')
print(len(refs), 'строк,', len(pages), 'стр.')
