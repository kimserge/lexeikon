# Index entries with the same headword that share one fragment: when the page has another, unowned block
# headed by the same word (a separately printed homonym), give it to the later entry.
import json, glob, os, re, sys, difflib
from match import nz
from run import key, cols, toks
REPO = '/home/claude/lexeikon'; FIRST = {1: 1012, 2: 2018, 3: 3004}
D = json.load(open(REPO + '/data/srz.json')); d = D['entries']
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
P = {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob('g/[0-9][0-9][0-9][0-9].json')}
allo = [(s, bi) for s in sorted(P) for bi in range(len(P[s]))]; ix = {o: n for n, o in enumerate(allo)}
ref = lambda e: (re.search(r'\x12([^\x13]*)\x13', e[1]) or [None, None])[1]
owned = set()
for e in d:
    r = ref(e)
    if r: owned.add(r.split(';')[0])
groups = {}
for i, e in enumerate(d):
    r = ref(e)
    if r: groups.setdefault((rows[i][0], r), []).append(i)
n = 0
for (hw, r), L in groups.items():
    if len(L) < 2: continue
    s0 = int(r[1:5]); nn = nz(hw).replace(' ', '')
    free = []
    for s in (s0, s0 + 1):
        for bi, b in enumerate(P.get(s, [])):
            k = key(s, b)
            if b.get('cont') or k in owned: continue
            T = toks(b['head'])
            if T and difflib.SequenceMatcher(None, nn, T[0]).ratio() >= 0.85 and (s, bi) > (s0, -1): free.append((s, bi, k))
    pairs = list(zip(sorted(L)[1:], free))
    if not free:                       # the earlier homonym may be the free block right before (OCR spoilt its head)
        bk = [(s, bi) for s in P for bi, b in enumerate(P[s]) if key(s, b) == r.split(';')[0]]
        if bk:
            s1, b1 = bk[0]
            if b1 > 0 and not P[s1][b1 - 1].get('cont') and key(s1, P[s1][b1 - 1]) not in owned and P[s1][b1 - 1]['col'] == P[s1][b1]['col']:
                pairs = [(sorted(L)[0], (s1, b1 - 1, key(s1, P[s1][b1 - 1])))]
    for i, (s, bi, k) in pairs:
        segs = [k]; m = ix[(s, bi)] + 1
        while m < len(allo) and P[allo[m][0]][allo[m][1]].get('cont') and allo[m][0] - s <= 1:
            segs.append(key(allo[m][0], P[allo[m][0]][allo[m][1]])); m += 1
        v = s // 1000; lab = 'Срезн. Доп.' if s >= 3848 else 'Срезн. ' + ['', 'I', 'II', 'III'][v]
        d[i][1] = re.sub(r'\x0b[^\x0b\x0c]*\x0c\x12[^\x13]*\x13', '\x0b%s, Col. %s\x0c\x12%s\x13' % (lab, cols(segs, FIRST[v]), ';'.join(segs)), d[i][1])
        owned.add(k); n += 1
print('homonyms separated', n)
if sys.argv[1:] == ['write']: json.dump(D, open(REPO + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
