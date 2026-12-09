#!/usr/bin/env python3
"""Выгрузить сомнительные места Чубинова (tools/tch/doubts.md) в проект ColLexEikôn для сверки со сканом.

python3 tools/tch/colcheck.py COLLEXEIKON_DIR [ID]      (ID по умолчанию dict-check-tch)

Каждая строка таблицы doubts.md (с. · статья · чтение · сомнение) — одна строка проекта: строка источника
(H, G, X, F, R, M) статьи, в которой стоит сомнительное чтение; после чтения ставится ⟨?⟩.
Колонка — «статья — сомнение». Фото — фрагмент скана статьи (tools/tch/scan/tNNNN.json).
refs.json хранит адрес строки источника (стр.:номер строки:метка), исходную строку и текст проекта — для colapply.py.
"""
import re, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '..', '..'))
_a = [x for x in sys.argv[1:] if not x.startswith('--')]; COL = _a[0]; PID = _a[1] if len(_a) > 1 else 'dict-check-tch'
P = os.path.join(COL, 'projects', PID); os.makedirs(P + '/img', exist_ok=True)
S = 1.2                       # thousandths of page width → px of the 1200-px scan
TAGS = ('H', 'G', 'X', 'F', 'R', 'M')
out = ['# ColLexEikôn — проверка словарей: Чубинов, Грузинско-русско-французский словарь (1840)',
       '# Сомнительные чтения из tools/tch/doubts.md; колонка — «статья — в чём сомнение», ⟨?⟩ — после сомнительного места.',
       '# Строка — строка источника: H заголовок, G значение {рус|фр}, X пример, F форма; _…_ — помета, [[…]] — источник, ⟦верно⇐напечатано⟧ — опечатка.',
       '# Правка: исправить текст (⟨?⟩ можно не убирать) · ✓ — чтение верно · ? — сомнение остаётся (с примечанием)',
       '@title Проверка словарей — Чубинов 1840', '@lang ka', '@dir ltr', '@blk off']
lay, refs, pages, seen, skip = {}, [], set(), set(), []
norm = lambda s: re.sub(r'[\s_{}|\[\]⟦⟧⇐,.;:()«»‘’"]+', ' ', s).strip()

def blocks(p):
    f = f'{R}/tools/tch/src/p{p:03d}.txt'
    if not os.path.exists(f): return []
    L = open(f, encoding='utf-8').read().split('\n'); B = []
    for i, t in enumerate(L):
        if t.startswith('= '): B.append({'hw': t[2:].split(' | ')[0].strip(), 'lines': []})
        elif B and t[:1] in TAGS and t[1:2] in (' ', '#'): B[-1]['lines'].append((i + 1, t))
    return B

SCAN = {}
def frag(p, hw):
    tag = f't{p:04d}'
    if tag not in SCAN:
        f = f'{R}/tools/tch/scan/{tag}.json'; SCAN[tag] = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    for s in SCAN[tag].get(hw, []):
        if s.startswith(tag + ':'): return tag, [int(v) for v in s.split(':')[1].split(',')]
    return None

rows = []
for t in open(f'{R}/tools/tch/doubts.md', encoding='utf-8').read().split('\n'):
    c = [x.strip() for x in t.strip().strip('|').split('|')]
    if not t.startswith('|') or len(c) < 4 or not re.match(r'^\d', c[0]): continue
    rows.append(c)

for c in rows:
    pg, art, rd, why = c[0], c[1], c[2], c[3]
    m = re.match(r'(\d+)(?:[–-](\d+))?$', pg)
    if not m: skip.append(t); continue
    p0 = int(m.group(1)); p1 = int(m.group(2) or p0)
    keys = [k.strip() for k in re.split(r'\s*[/,]\s*', art) if k.strip()]
    hit = None
    for p in range(p0, p1 + 1):
        for b in blocks(p):
            hb = re.sub(r'^\d+\.', '', b['hw'])
            if b['hw'] in keys or hb in keys or any(re.sub(r'^\d+\.', '', k) == hb for k in keys):
                hit = (p, b); break
        if hit: break
    if not hit: skip.append(f'{pg} | {art} | {rd}'); continue
    p, b = hit
    if not b['lines']: skip.append(f'{pg} | {art} | {rd}'); continue
    # строка с сомнительным чтением: точное вхождение, иначе по словам, иначе заголовок
    ln, src = b['lines'][0]; pos = -1
    r = rd.strip('«»"` ')
    cand = [x for x in b['lines'] if r and r in x[1]]
    if cand: ln, src = cand[0]; pos = src.index(r) + len(r)
    else:
        W = [w for w in norm(r).split() if len(w) > 1]
        if W:
            sc = max(b['lines'], key=lambda x: sum(w in x[1] for w in W))
            if sum(w in sc[1] for w in W): ln, src = sc
    pre, _, txt = src.partition(' ')
    if pos >= 0: pos -= len(pre) + 1; shown = txt[:pos] + '⟨?⟩' + txt[pos:]
    else: shown = txt + ' ⟨?⟩'
    fr = frag(p, b['hw'])
    if not fr: skip.append(f'{pg} | {art} | {rd} (нет скана)'); continue
    tag, (x0, y0, x1, y1) = fr
    w = re.sub(r'\s+', ' ', why)[:90]
    col = f"{b['hw']} — {w}" if w else b['hw']
    while (tag, col) in seen: col += "'"
    seen.add((tag, col)); pages.add(tag)
    out += ['', f'@page img/{tag}.webp', f'@folio Tchoub 1840, p. {p}', f'@col {col}', shown]
    refs.append({'ref': f'{p}:{ln}:{pre}', 'src': src, 'o': shown, 'doubt': ' · '.join(c[:4])})
    box = (round(x0 * S), round(y0 * S), round(x1 * S), round(y1 * S))
    lay[f'img/{tag}.webp|{col}'] = {'x0': box[0] - 6, 'x1': box[2] + 6, 'ys': [round((box[1] + box[3]) / 2)], 'lh': box[3] - box[1] + 8}

open(P + '/text.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
json.dump(lay, open(P + '/layout.json', 'w'), ensure_ascii=False, indent=1)
json.dump(refs, open(P + '/refs.json', 'w'), ensure_ascii=False, indent=0)
for tag in sorted(pages): shutil.copy(f'{R}/data/tch-scan/{tag}.webp', f'{P}/img/{tag}.webp')
print(len(refs), 'строк,', len(pages), 'стр.;', len(skip), 'строк doubts.md не найдено')
if '--skipped' in sys.argv: print('\n'.join(skip))
