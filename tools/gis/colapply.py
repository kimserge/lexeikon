#!/usr/bin/env python3
"""Применить результаты проверки ColLexEikôn (проект dict-check) к источнику Гисмонди.

python3 tools/gis/colapply.py COLLEXEIKON_DIR [-n]

Строки проекта сопоставляются с refs.json по порядку (pg|col|исходный текст).
  ✓ (st=ok)          — текст строки (правленый или нет), пометки (?) снимаются;
  ? (st=q)           — текст строки, пометки (?) остаются (правка текста применяется);
  без статуса, правка — текст как есть (оставленные (?) остаются сомнением);
  без статуса, без правки — ничего.
(?) в тексте проекта = (?Lê) в источнике.
"""
import json, re, sys, os, glob

col = sys.argv[1]
dry = '-n' in sys.argv
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(col, 'projects/dict-check')
refs = json.load(open(os.path.join(P, 'refs.json')))
res = json.load(open(os.path.join(col, 'results/dict-check/collation.json')))
lines = res['lines']
assert len(lines) == len(refs), (len(lines), len(refs))

edits = {}
stat = {'ok': 0, 'q': 0, 'edit': 0, 'skip': 0}
for r, l in zip(refs, lines):
    o, t, st = l.get('o', l.get('t')), l.get('t', l.get('o')), l.get('st', '')
    assert o == r['o'], (r, o)
    if st == 'ok':
        new = t.replace('(?)', '')
    elif st == 'q' or t != o:
        new = t
    else:
        stat['skip'] += 1
        continue
    stat[st or 'edit'] += 1
    p, ln, pre = r['ref'].split(':')
    edits.setdefault(int(p), []).append((int(ln), pre, new.replace('(?)', '(?Lê)').strip(), l.get('note', '')))

for p, E in sorted(edits.items()):
    f = os.path.join(R, f'tools/gis/src/p{p:03d}.txt')
    L = open(f).read().split('\n')
    for ln, pre, new, note in E:
        old = L[ln - 1]
        assert old.startswith(pre + ' ') and '?Lê' in old, (f, ln, old)
        L[ln - 1] = pre + ' ' + new
        if old != L[ln - 1]:
            print(f'p{p} {ln}: {old}\n      → {L[ln-1]}' + (f'   # {note}' if note else ''))
    if not dry:
        open(f, 'w').write('\n'.join(L))
print(stat)
