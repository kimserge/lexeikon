# '?'-only meanings: shown as grey sans '(?)', followed by the Greek/Latin that Sreznevsky gives at the headword
# (greek.tsv: entry index, text). Markers .. render as <span class="gq">.
import json, re
REPO = '/home/claude/lexeikon'
D = json.load(open(REPO + '/data/srz.json')); d = D['entries']
G = dict(l.rstrip('\n').split('\t') for l in open('greek.tsv'))
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
n = 0
for i, r in enumerate(rows):
    if r[3].strip() not in ('?', '(?)'): continue
    t = G.get(str(i)); new = '(?)' + (' ' + t if t else '') + ''
    d[i][1], k = re.subn(r'(\n|^)(?:\?(?: [^\n]*)?|[^]*)\n', lambda m: m.group(1) + new + '\n', d[i][1], count=1)
    n += bool(k and t)
json.dump(D, open(REPO + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('greek', n)
