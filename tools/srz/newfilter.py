# New matches (absent from the published data) must have a headword of about the same length as the index form
# (±1 letter) unless the similarity is high: near-neighbour words of different length were the typical error.
import json, re, subprocess, glob, os, sys
import run
from run import key, toks
from match import nz
R = '/home/claude/lexeikon'
D = json.load(open(R + '/data/srz.json')); d = D['entries']
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
P = {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob('g/[0-9][0-9][0-9][0-9].json')}
bk = {key(s, b): b for s in P for b in P[s]}
old = json.loads(subprocess.run(['git', '-C', R, 'show', 'HEAD:data/srz.json'], capture_output=True, text=True).stdout)['entries']
seg = lambda e: (re.search(r'\x12([^;\x13]*)', e[1]) or [None, None])[1]
drop = []; keep = []
for i, e in enumerate(d):
    if not seg(e) or seg(old[i]): continue
    b = bk.get(seg(e))
    if not b: keep.append(i); continue           # split fragments (word / Transkribus passes) keep their own checks
    n = nz(rows[i][0].split()[0]).replace(' ', '')
    L = [len(toks(h)[0]) for h in run.heads(b) if toks(h)]
    if run.sim(rows[i][0], b) >= 0.85 or any(abs(l - len(n)) <= 1 for l in L): keep.append(i)
    else: drop.append(i)
print('new kept', len(keep), 'dropped', len(drop))
if sys.argv[1:] == ['write']:
    for i in drop: d[i][1] = old[i][1]
    json.dump(D, open(R + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(keep, open('/tmp/keep.json', 'w'))
