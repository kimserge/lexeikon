# Index entries that are forms inside a neighbouring printed entry (reflexive -СѦ, derived forms):
# share the fragment of the previous (or next) matched entry on the same page when the stems agree.
import json, re, sys, os
from match import nz
REPO = '/home/claude/lexeikon'
D = json.load(open(REPO + '/data/srz.json')); d = D['entries']
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
def stem(w):
    w = nz(w).replace(' ', '')
    return re.sub(r'(СЯ|СЪ)$', '', w)
def pre(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y: break
        n += 1
    return n
ref = lambda e: re.search(r'\x0b[^\x0b]*\x0c\x12[^\x13]*\x13', e[1])
new = {}
for i, e in enumerate(d):
    if '\x12' in e[1] or not rows[i][4].isdigit(): continue
    pg = int(rows[i][4]); a = stem(rows[i][0]); best = None
    for j in (i - 1, i - 2, i + 1):
        if not (0 <= j < len(d)) or '\x12' not in d[j][1] or not rows[j][4].isdigit() or abs(int(rows[j][4]) - pg) > 0: continue
        b = stem(rows[j][0]); p = pre(a, b)
        if len(a) >= 3 and a == b:   # same stem: reflexive form of the verb, or the same word repeated in the index
            best = j; break
    if best is not None: new[i] = best
print('new', len(new))
if sys.argv[1] == 'dry':
    import random; random.seed(5)
    for i in random.sample(sorted(new), 25): print(rows[i][0], '->', rows[new[i]][0])
else:
    for i, j in new.items():
        t = d[i][1].split('\n'); t[-1] = ref(d[j]).group(0); d[i][1] = '\n'.join(t)
    json.dump(D, open(REPO + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print('total', sum('\x12' in e[1] for e in d))
