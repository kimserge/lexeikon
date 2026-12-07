#!/usr/bin/env python3
"""Применить результаты сверки ColLexEikôn (проект dict-check-brk) к источнику Брокельмана.

python3 tools/brk/colapply.py COLLEXEIKON_DIR [ID] [-n]
Строки проекта сопоставляются с refs.json по порядку. Правленый текст заменяет строку источника
(метка строки — H/W/P/E/G/N — сохраняется). ✓ и ? без правки ничего не меняют; примечания печатаются.
После применения: python3 tools/brk/build.py && python3 tools/brk/rdf.py, затем заново colcheck.py.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '..', '..'))
a = [x for x in sys.argv[1:] if not x.startswith('-')]; dry = '-n' in sys.argv
col = a[0]; pid = a[1] if len(a) > 1 else 'dict-check-brk'
refs = json.load(open(os.path.join(col, 'projects', pid, 'refs.json')))
lines = json.load(open(os.path.join(col, 'results', pid, 'collation.json')))['lines']
assert len(lines) == len(refs), (len(lines), len(refs))
edits, st = {}, {'ok': 0, 'q': 0, 'edit': 0, 'note': 0}
for r, l in zip(refs, lines):
    o, t = l.get('o', l.get('t')), l.get('t', l.get('o')); assert o == r['o'], (r, o)
    if l.get('st') in ('ok', 'q'): st[l['st']] += 1
    if l.get('note'): st['note'] += 1; print(f"примечание {r['ref']}: {l['note']}  ({t})")
    if t != o:
        st['edit'] += 1; p, ln, pre = r['ref'].split(':'); edits.setdefault(int(p), []).append((int(ln), pre, o, t.strip()))
for p, E in sorted(edits.items()):
    f = os.path.join(R, f'tools/brk/src/p{p}.txt'); L = open(f, encoding='utf-8').read().split('\n')
    for ln, pre, o, new in E:
        old = L[ln - 1]; assert old == pre + ' ' + o, (f, ln, old)
        L[ln - 1] = pre + ' ' + new; print(f'p{p} {ln}: {old}\n      → {L[ln-1]}')
    if not dry: open(f, 'w', encoding='utf-8').write('\n'.join(L))
print(st)
