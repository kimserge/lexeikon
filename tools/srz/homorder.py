# Homonyms in page order: when a page (or two consecutive scans) has as many blocks headed by a word as the
# index has entries with that headword pointing there, assign them in order (index order = print order).
import json, glob, os, re, sys, difflib, collections
import run
from run import key, cols, toks
from match import nz
REPO = '/home/claude/lexeikon'; FIRST = {1: 1012, 2: 2018, 3: 3004}
D = json.load(open(REPO + '/data/srz.json')); d = D['entries']
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
P = {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob('g/[0-9][0-9][0-9][0-9].json')}
allo = [(s, bi) for s in sorted(P) for bi in range(len(P[s]))]; ix = {o: n for n, o in enumerate(allo)}
ref = lambda e: (re.search(r'\x12([^\x13]*)\x13', e[1]) or [None, None])[1]
owner = collections.defaultdict(set)
for i, e in enumerate(d):
    r = ref(e)
    if r: owner[r.split(';')[0]].add(i)
grp = collections.defaultdict(list)
for i, e in enumerate(d):
    r = ref(e)
    if r: grp[rows[i][0]].append((i, int(r[1:5])))
n = 0
for hw, L in grp.items():
    if len(L) < 2: continue
    nn = nz(hw).replace(' ', '')
    for s0 in sorted({s for _, s in L}):
        E = sorted(i for i, s in L if s in (s0, s0 + 1))
        if len(E) < 2: continue
        seq = [(s, bi) for s in (s0, s0 + 1) for bi, b in enumerate(P.get(s, [])) if not b.get('cont')]
        def r(o):
            return max([difflib.SequenceMatcher(None, nn, toks(h)[0].lstrip('|1')).ratio() - (0 if abs(len(toks(h)[0]) - len(nn)) <= 2 else 1) for h in run.heads(P[o[0]][o[1]]) if toks(h)] + [0])
        Bk = []
        for k, o in enumerate(seq):
            if r(o) >= 0.85:
                a2 = k
                while a2 > 0 and r(seq[a2 - 1]) >= 0.4: a2 -= 1
                b2 = k
                while b2 + 1 < len(seq) and r(seq[b2 + 1]) >= 0.4: b2 += 1
                Bk = seq[a2:b2 + 1]; break
        if len(Bk) != len(E): continue
        for i, (s, bi) in zip(E, Bk):
            k = key(s, P[s][bi])
            if ref(d[i]).split(';')[0] == k: continue
            if owner[k] - set(E): continue                  # block belongs to another headword
            segs = [k]; m = ix[(s, bi)] + 1
            while m < len(allo) and P[allo[m][0]][allo[m][1]].get('cont') and allo[m][0] - s <= 1:
                segs.append(key(allo[m][0], P[allo[m][0]][allo[m][1]])); m += 1
            v = s // 1000; lab = 'Срезн. Доп.' if s >= 3848 else 'Срезн. ' + ['', 'I', 'II', 'III'][v]
            d[i][1] = re.sub(r'\x0b[^\x0b\x0c]*\x0c\x12[^\x13]*\x13', '\x0b%s, Col. %s\x0c\x12%s\x13' % (lab, cols(segs, FIRST[v]), ';'.join(segs)), d[i][1]); n += 1
        break
print('homonyms re-ordered', n)
if sys.argv[1:] == ['write']: json.dump(D, open(REPO + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
