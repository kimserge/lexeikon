#!/usr/bin/env python3
"""Выгрузить из Брокельмана (tools/brk/src) строки с ⟨?⟩ в проект ColLexEikôn для сверки со сканом.

python3 tools/brk/colcheck.py COLLEXEIKON_DIR [ID]      (ID по умолчанию dict-check-brk)

Каждая строка источника с текстом (H, W, P, E, G, N, V) — одна строка проекта; колонка — словарная статья
(если статья в книге на двух колонках или страницах — «статья (2)» …). Фото — фрагмент скана из S-строки.
refs.json хранит адрес строки источника (стр.:номер строки:метка) и исходный текст — для colapply.py.
"""
import re, glob, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '..', '..'))
COL = sys.argv[1]; PID = sys.argv[2] if len(sys.argv) > 2 else 'dict-check-brk'
P = os.path.join(COL, 'projects', PID); os.makedirs(P + '/img', exist_ok=True)
S = 1.2                       # thousandths of page width → px of the 1200-px scan
TAGS = ('H', 'W', 'P', 'V', 'E', 'G', 'N')
ONLY = '⟨?⟩'
out = ['# ColLexEikôn — проверка словарей: Brockelmann, Lexicon Syriacum (2-е изд., 1928)',
       '# Только строки с ⟨?⟩ — нечитаемое место или неуверенное чтение (слово⟨?⟩); колонка — словарная статья.',
       '# Правка: вписать прочитанное вместо ⟨?⟩ (или убрать ⟨?⟩ после верного слова), ✓ · ? — сомнение остаётся (с примечанием)',
       '@title Проверка словарей — Brockelmann', '@lang syr', '@dir ltr', '@blk off']
lay, refs, pages, seen = {}, [], set(), set()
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
            lay[f'img/{pg}.webp|{col}'] = {'x0': round(x0 * S) - 6, 'x1': round(x1 * S) + 6,
                                           'ys': [round((y0 + lh * (q + .5)) * S) for q, _ in keep], 'lh': max(24, round(lh * S))}
open(P + '/text.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
json.dump(lay, open(P + '/layout.json', 'w'), ensure_ascii=False, indent=1)
json.dump(refs, open(P + '/refs.json', 'w'), ensure_ascii=False, indent=0)
for pg in sorted(pages): shutil.copy(f'{R}/data/brk-scan/{pg}.webp', f'{P}/img/{pg}.webp')
print(len(refs), 'строк,', len(pages), 'стр.')
