"""check.py [page] : list (?) words and Armenian words not found in Bedrossian / Calfa / Künzle / Miskgian headwords."""
import json, re, sys, os, glob, unicodedata
R = os.path.join(os.path.dirname(__file__), '..', '..', 'data')
def norm(w):
    w = w.lower().replace('և', 'եւ').replace('օ', 'աւ')
    return re.sub(r'[^ա-և]', '', w)
HW = {}
for k in ('hy', 'hyf', 'kun', 'mis', 'ciak'):
    try:
        d = json.load(open(os.path.join(R, k + '.json')))
    except Exception:
        continue
    for e in d['entries']:
        HW.setdefault(norm(str(e[0]).split(',')[0]), set()).add(k)
keys = sorted(HW)
def near(w):
    import difflib
    return difflib.get_close_matches(norm(w), keys, n=3, cutoff=0.75)
files = sorted(glob.glob(os.path.join(os.path.dirname(__file__), 'src', 'p%s*.txt' % (sys.argv[1] if len(sys.argv) > 1 else ''))))
for f in files:
    for ln in open(f, encoding='utf-8'):
        if ln.startswith('#'):
            continue
        if ln.startswith('= '):
            w = ln[2:].split('|')[0].strip().rstrip('²³')
            if norm(w) not in HW:
                print(os.path.basename(f), 'HW', w, '→', near(w))
            continue
        for m in re.finditer(r'([Ա-և՛-՟·]+)\(\?\)', ln):
            w = m.group(1)
            print(os.path.basename(f), '?', w, ('OK ' + ','.join(sorted(HW[norm(w)]))) if norm(w) in HW else '→ ' + str(near(w)))
