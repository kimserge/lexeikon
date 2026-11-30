# Blocks that start no entry (false starts: an outdented lowercase sense paragraph, a citation line) belong to
# the entry before them: extend that entry's fragment over them and over the continuation blocks that follow.
import json, glob, os, re, sys
from run import key, cols
REPO = '/home/claude/lexeikon'; K = 1000 / 1240; FIRST = {1: 1012, 2: 2018, 3: 3004}
D = json.load(open(REPO + '/data/srz.json')); d = D['entries']
P = {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob('g/[0-9][0-9][0-9][0-9].json')}
allo = [(s, bi) for s in sorted(P) for bi in range(len(P[s]))]
ix = {key(s, P[s][bi]): n for n, (s, bi) in enumerate(allo)}
REFLINE = re.compile(r'^\W*(Ср|См|Ср\.|См\.)[\s.:]', re.I)
rowsx = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
bykey = {key(s, b): b for s in P for b in P[s]}
nfix = 0
for i, e in enumerate(d):              # 'Ср. ...' / 'См. ...' lines (etymology, references) never start an entry
    m = re.search(r'\x12([^;\x13]*)', e[1])
    if m and m.group(1) in bykey and REFLINE.match(bykey[m.group(1)]['head'] or ''):
        v = int(m.group(1)[1:5]) // 1000; lab = 'Срезн. Доп.' if int(m.group(1)[1:5]) >= 3848 else 'Срезн. ' + ['', 'I', 'II', 'III'][v]
        sc = rowsx[i][4] if rowsx[i][4].isdigit() else m.group(1)[1:5]
        e[1] = re.sub(r'\x0b[^\x0b\x0c]*\x0c\x12[^\x13]*\x13', '\x0b%s\x0c\x14%s\x15' % (lab, sc), e[1]); nfix += 1
print('reference lines released', nfix)
starts = {}                       # block index -> True if some fragment begins inside it
refs = {}
for i, e in enumerate(d):
    m = re.search(r'\x12([^\x13]*)\x13', e[1])
    if not m: continue
    segs = m.group(1).split(';'); refs[i] = segs
    for g in segs[:1]:
        s, b = g.split(':'); s = int(s[1:]); x0, y0, x1, y1 = [int(v) / K for v in b.split(',')]
        for bi, bl in enumerate(P.get(s, [])):
            if bl['x0'] - 3 <= x0 + 2 <= bl['x1'] and bl['y0'] <= y0 + 12 <= bl['y1'] - 4: starts[ix[key(s, bl)]] = True   # blocks overlap by a few px
import difflib
from match import nz
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
names = {}
for r in rows:
    if r[4].isdigit(): names.setdefault(int(r[4]), []).append(nz(r[0]).replace(' ', ''))
def realstart(s, b, own=''):
    h = b['head'].strip(); t = re.split(r'[\s,—=:-]+', h)[0] if h else ''
    if len(t) >= 3 and sum(c.isupper() for c in t) >= 0.6 * len(t): return True       # headword in capitals
    tt = nz(t).replace(' ', '')
    if len(tt) < 3: return False
    for p in (s - 1, s, s + 1):
        for n in names.get(p, []):
            if own and difflib.SequenceMatcher(None, n, own).ratio() >= 0.8: continue   # the entry's own headword or its variant
            if abs(len(n) - len(tt)) <= 3 and difflib.SequenceMatcher(None, n, tt).ratio() >= 0.8: return True   # an index headword
    return False
def belongs(b, hw):
    # a sense line ('— ...') or a phrase that repeats the entry's headword ('дьржати гнѣвъ' under ГНѢВЪ)
    h = b['head'].strip()
    if h[:1] in '—-–' or REFLINE.match(h): return True
    n = nz(hw).replace(' ', '')
    for t in [t for t in re.split(r'[^\w]+', h) if len(t) >= 3][:3]:
        if t[:1].islower() and difflib.SequenceMatcher(None, n, nz(t)).ratio() >= 0.7: return True
    return False
ext = {}
for i, segs in refs.items():
    last = segs[-1]; hw = rows[i][0]
    if last not in ix:                            # fragment begun inside a block (split): if it runs to that block's end, go on from the block
        sc, bb = last.split(':'); sc = int(sc[1:]); x0, y0, x1, y1 = [int(v) for v in bb.split(',')]
        hit = [key(sc, b) for b in P.get(sc, []) if abs(round(b['x0'] * K) - x0) <= 2 and abs(round(b['y1'] * K) - y1) <= 2]
        if not hit: continue
        last = hit[0]
    n = ix[last] + 1; add = []
    while n < len(allo) and n not in starts:
        s, bi = allo[n]
        if s - int(last[1:5]) > 1: break
        if not P[s][bi].get('cont') and (realstart(s, P[s][bi], nz(hw).replace(' ', '')) or not belongs(P[s][bi], hw)): break
        add.append(key(s, P[s][bi])); n += 1
        if len(add) > 12: add = []; break         # runaway: something is wrong, skip
    if add:
        # sanity: an orphan run never jumps over a column that holds another entry's start (checked by 'starts')
        ext[i] = segs + add
print('entries extended', len(ext), 'blocks added', sum(len(v) - len(refs[i]) for i, v in ext.items()))
if sys.argv[1] == 'write':
    for i, segs in ext.items():
        s0 = int(segs[0][1:5]); v = s0 // 1000; lab = 'Срезн. Доп.' if s0 >= 3848 else 'Срезн. ' + ['', 'I', 'II', 'III'][v]
        d[i][1] = re.sub(r'\x0b[^\x0b\x0c]*\x0c\x12[^\x13]*\x13', '\x0b%s, Col. %s\x0c\x12%s\x13' % (lab, cols(segs, FIRST[v]), ';'.join(segs)), d[i][1])
    json.dump(D, open(REPO + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
else:
    for i in list(ext)[:0]: pass
    print([(d[i][0], len(refs[i]), len(ext[i])) for i in ext if d[i][0] in ('скрижаль',)])
