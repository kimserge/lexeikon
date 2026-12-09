#!/usr/bin/env python3
"""Применить результаты сверки ColLexEikôn (проект dict-check-dozy) к источнику Дози.

python3 tools/dozy/colapply.py COLLEXEIKON_DIR [ID] [-n]
Строки проекта сопоставляются с refs.json по порядку. Правленая форма заменяет форму в строке источника
(заглавное слово «@… HW<TAB>» или слово корня «> HW | …»). ✓ без правки снимает ⟨?⟩; ? оставляет; примечания печатаются.
После применения: python3 tools/dozy/build.py && python3 tools/dozy/rdf.py, затем заново colcheck.py.
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(HERE, '..', '..'))
a = [x for x in sys.argv[1:] if not x.startswith('-')]; dry = '-n' in sys.argv
col = a[0]; pid = a[1] if len(a) > 1 else 'dict-check-dozy'
refs = json.load(open(os.path.join(col, 'projects', pid, 'refs.json')))
lines = json.load(open(os.path.join(col, 'results', pid, 'collation.json')))['lines']
assert len(lines) == len(refs), (len(lines), len(refs))
st = {'ok': 0, 'q': 0, 'edit': 0, 'note': 0}; edits = {}
for r, l in zip(refs, lines):
    o, t = l.get('o', l.get('t')), (l.get('t', l.get('o')) or '').strip(); assert o == r['o'], (r, o)
    if l.get('note'): st['note'] += 1; print(f"примечание {r['ref']}: {l['note']}  ({t})")
    if l.get('st') == 'ok' and t == o: t = o.replace('⟨?⟩', ''); st['ok'] += 1
    elif l.get('st') == 'q': st['q'] += 1; continue
    if t != o:
        st['edit'] += 1; p, ln = r['ref'].split(':'); edits.setdefault(int(p), []).append((int(ln), o, t))
for p, E in sorted(edits.items()):
    f = os.path.join(R, f'tools/dozy/src/p{p:04d}.txt'); L = open(f, encoding='utf-8').read().split('\n')
    for ln, o, new in E:
        old = L[ln - 1]
        if old.startswith('> '): assert old.startswith('> ' + o + ' | '), (f, ln, old); L[ln - 1] = '> ' + new + old[2 + len(o):]
        else:
            m = re.match(r'(@\S+ )', old); assert old[m.end():].startswith(o + '\t') or old[m.end():] == o, (f, ln, old)
            L[ln - 1] = m.group(1) + new + old[m.end() + len(o):]
        print(f'p{p} {ln}: {old[:60]}\n      → {L[ln-1][:60]}')
    if not dry: open(f, 'w', encoding='utf-8').write('\n'.join(L))
print(st)
