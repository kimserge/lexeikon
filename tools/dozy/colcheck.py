#!/usr/bin/env python3
"""Выгрузить из Дози (tools/dozy/src) формы, помеченные ⟨?⟩, в проект ColLexEikôn для сверки со сканом.

python3 tools/dozy/colcheck.py COLLEXEIKON_DIR [ID]      (ID по умолчанию dict-check-dozy)

⟨?⟩ ставится после заглавного слова или слова корня, чтение которого расходится с внутренней сверкой
(разница в точках и т. п.). Каждая такая форма — одна строка проекта; колонка — статья Дози; фото — фрагмент
скана статьи (data/dozy-scan). refs.json хранит адрес (стр.:строка источника) и форму — для colapply.py.
"""
import re, glob, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '..', '..'))
a = [x for x in sys.argv[1:] if not x.startswith('--')]; COL = a[0]; PID = a[1] if len(a) > 1 else 'dict-check-dozy'
P = os.path.join(COL, 'projects', PID); os.makedirs(P + '/img', exist_ok=True)
S = 1.2                       # thousandths of page width -> px of the 1200-px scan
H = re.compile(r'[ً-ْٰـّ]')
D = {e[0]: e[1] for e in json.load(open(f'{R}/data/dozy.json', encoding='utf-8'))['entries']}
out = ['# ColLexEikôn — проверка словарей: Dozy, Supplément aux dictionnaires arabes (1881)',
       '# Только формы с ⟨?⟩ — чтение расходится со сверкой; колонка — статья Дози.',
       '# Правка: исправить форму по скану и убрать ⟨?⟩ (или только убрать ⟨?⟩, если форма верна), ✓ · ? — сомнение остаётся (с примечанием)',
       '@title Проверка словарей — Dozy', '@lang ar', '@dir rtl', '@blk off']
lay, refs, pages, seen = {}, [], set(), set(); art = None; sub = 0
for f in sorted(glob.glob(f'{R}/tools/dozy/src/p*.txt')):
    pg = int(f[-8:-4])
    for n, l in enumerate(open(f, encoding='utf-8').read().split('\n'), 1):
        if l.startswith('@'):
            art = H.sub('', l.split(' ', 1)[1].split('\t')[0]).replace('⟨?⟩', '').strip(); sub = 0; form = l.split(' ', 1)[1].split('\t')[0]
        elif l.startswith('> '):
            sub += 1; form = l[2:].split(' | ')[0]
        else:
            continue
        if '⟨?⟩' not in form or art not in D: continue
        frs = re.search(r'\x12([^\x13]*)\x13', D[art]).group(1).split(';')
        nsub = max(1, D[art].count('\x06'))
        fr = frs[0] if sub == 0 else frs[min(len(frs) - 1, (sub - 1) * len(frs) // nsub)]
        p, c = fr.split(':'); x0, y0, x1, y1 = [int(v) for v in c.split(',')]
        col = art
        while (p, col) in seen: col += "'"
        seen.add((p, col)); pages.add(p)
        out += ['', f'@page img/{p}.webp', f'@folio Dozy I, p. {int(p[2:])}', f'@col {col}', form]
        refs.append({'ref': f'{pg}:{n}', 'o': form})
        box = (round(x0 * S), round(y0 * S), round(x1 * S), round(y1 * S))
        lay[f'img/{p}.webp|{col}'] = {'x0': box[0] - 6, 'x1': box[2] + 6, 'ys': [round((box[1] + box[3]) / 2)], 'lh': box[3] - box[1] + 8}
open(P + '/text.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
json.dump(lay, open(P + '/layout.json', 'w'), ensure_ascii=False, indent=1)
json.dump(refs, open(P + '/refs.json', 'w'), ensure_ascii=False, indent=0)
for p in sorted(pages): shutil.copy(f'{R}/data/dozy-scan/{p}.webp', f'{P}/img/{p}.webp')
print(len(refs), 'форм,', len(pages), 'стр.')
