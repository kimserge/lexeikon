#!/usr/bin/env python3
"""Применить результаты сверки ColLexEikôn (проект dict-check-tch) к источнику Чубинова.

python3 tools/tch/colapply.py COLLEXEIKON_DIR [ID] [-n]
Строки проекта сопоставляются с refs.json по порядку. Правленый текст (без ⟨?⟩) заменяет строку источника
(метка строки — H/G/X/F/R/M — сохраняется). ✓ и ? без правки ничего не меняют; примечания печатаются.
После применения: build.py, rdf.py; если менялся заголовок — scan.py для страницы; затем снова colcheck.py.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '..', '..'))
a = [x for x in sys.argv[1:] if not x.startswith('-')]; dry = '-n' in sys.argv
col = a[0]; pid = a[1] if len(a) > 1 else 'dict-check-tch'
refs = json.load(open(os.path.join(col, 'projects', pid, 'refs.json')))
lines = json.load(open(os.path.join(col, 'results', pid, 'collation.json')))['lines']
assert len(lines) == len(refs), (len(lines), len(refs))
edits, st = {}, {'ok': 0, 'q': 0, 'edit': 0, 'note': 0}
for r, l in zip(refs, lines):
    o, t = l.get('o', l.get('t')), l.get('t', l.get('o')); assert o == r['o'], (r, o)
    if l.get('st') in ('ok', 'q'): st[l['st']] += 1
    if l.get('note'): st['note'] += 1; print(f"примечание {r['ref']}: {l['note']}  ({t})")
    if t != o:
        st['edit'] += 1; p, ln, pre = r['ref'].split(':')
        edits.setdefault(int(p), []).append((int(ln), r['src'], pre + ' ' + t.replace('⟨?⟩', '').strip()))
for p, E in sorted(edits.items()):
    f = os.path.join(R, f'tools/tch/src/p{p:03d}.txt'); L = open(f, encoding='utf-8').read().split('\n')
    for ln, src, new in E:
        assert L[ln - 1] == src, (f, ln, L[ln - 1])
        L[ln - 1] = new; print(f'p{p} {ln}: {src}\n      → {new}')
    if not dry: open(f, 'w', encoding='utf-8').write('\n'.join(L))
print(st)
