# Hand-made links (headword OCR hopeless): manual.json {index headword: [scan, block index in g/<scan>.json]}
import json, re, glob, os
from run import key, cols
REPO = '/home/claude/lexeikon'; FIRST = {1: 1012, 2: 2018, 3: 3004}
D = json.load(open(REPO + '/data/srz.json')); d = D['entries']
P = {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob('g/[0-9][0-9][0-9][0-9].json')}
allo = [(s, bi) for s in sorted(P) for bi in range(len(P[s]))]; ix = {o: n for n, o in enumerate(allo)}
for hw, (s, pat) in json.load(open('manual.json')).items():
    bi = [k for k, b in enumerate(P[s]) if pat in (b['head'] + b.get('head2', '')).upper()][0]
    segs = [key(s, P[s][bi])]; m = ix[(s, bi)] + 1
    while m < len(allo) and P[allo[m][0]][allo[m][1]].get('cont') and allo[m][0] - s <= 1:
        segs.append(key(allo[m][0], P[allo[m][0]][allo[m][1]])); m += 1
    v = s // 1000
    for e in d:
        if e[0] == hw:
            e[1] = re.sub(r'\x0b[^\x0b\x0c]*\x0c(\x12[^\x13]*\x13|\x14[^\x15]*\x15)', '\x0bСрезн. %s, Col. %s\x0c\x12%s\x13' % (['', 'I', 'II', 'III'][v], cols(segs, FIRST[v]), ';'.join(segs)), e[1])
json.dump(D, open(REPO + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('manual', len(json.load(open('manual.json'))))
