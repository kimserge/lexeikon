# Greek/Latin equivalents read from the scans for entries whose meaning is only '?': greek.tsv (entry index, text)
import json, re
REPO = '/home/claude/lexeikon'
D = json.load(open(REPO + '/data/srz.json')); d = D['entries']
n = 0
rows = [l.rstrip('\n').split('\t') for l in open('srz.tsv')]
for i, r in enumerate(rows):                      # reset: '?'-only meanings get no text unless listed below
    if r[3].strip() in ('?', '(?)'): d[i][1] = re.sub(r'(\n|^)\? [^\n]*\n', lambda m: m.group(1) + '?\n', d[i][1], count=1)
for l in open('greek.tsv'):
    i, t = l.rstrip('\n').split('\t'); e = d[int(i)]
    new, k = re.subn(r'(\n|^)\?(?: [^\n]*)?\n', lambda m: m.group(1) + '? ' + t + '\n', e[1], count=1)
    if k: e[1] = new; n += 1
json.dump(D, open(REPO + '/data/srz.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('greek', n)
