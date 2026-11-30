#!/usr/bin/env python3
"""Build data/lem/ar-rg.json: Arabic root -> 1–2 short main meanings from Lane.

Used by proj.html (root suggestions in user dictionaries).
Priority: the root verb (data/lem/ar.json "r") and other verb forms of the root,
then the first noun/adjective entry with a real definition (prefixed by the word).
"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
D = os.path.join(os.path.dirname(__file__), '..', '..', 'data')
L = json.load(open(f'{D}/lane.json', encoding='utf8'))['entries']
A = json.load(open(f'{D}/lem/ar.json', encoding='utf8'))
HW = {}
for a, b in json.load(open(f'{D}/hw/ar.json', encoding='utf8')): HW.setdefault(a, b)
roots = sorted({x[1] for v in A['w'].values() for x in v if x[1]})

AR = re.compile(r'[؀-ۿ]')
DIAC = re.compile(r'[ً-ٰٟ]')

def clean(t):
    t = re.sub(r'\x0b.*?\x0c', '', t, flags=re.S)        # citations
    t = re.sub(r'[\x02\x03⁣↗↗*]', '', t)
    t = re.sub(r'\[[^\]]*\]', '', t)                      # editorial brackets
    for _ in range(3): t = re.sub(r'\([^()]*\)', '', t)  # parentheses
    return re.sub(r'\s+', ' ', t).strip()

BAD = re.compile(r'^(see|and |or |inf\.? ?n|pl\.|dual|fem|a dial|a dialectal|a word|you say|it is said|one says|its |the verb|this|q\. ?q|quasi|is an|is a |is the|also|aor|accord|as in|like |a subst|sing\.|coll|n\. un|dim\.|syn|a\. ?n|mentioned|said to be|meaning|signifies|i\. ?e|the former|the latter|it is|is also)', re.I)

EN = re.compile(r'(?<![\w-])(?:He|She|It|They|A|An|The|To|Any|[A-Z][a-z]{3,}ing|[A-Z][a-z]{2,})\b[^\u0600-\u06FF]*')
JUNK = re.compile(r'^(?:You say|It is said|One says|Secondly|In the Kur|But|Hence|Also|And|Or|See|Thus|So|This|That|When|If|As|Accord|Respecting|Some|Others|Freytag|Golius|Lth|Fr|Mtr|Kull|Aboo|Ibn|El-|Er-|Es-|En-|Et-|Esh-|Ez-|Ed-|Ex|Q|TA|IAar|Az|Msb|Mgh|Sgh|Ks|Th|AHeyth|ISk|ISd|IKtt|IF|Bd|Jel|Kh|T|S|M|K|A|L)\b')
OKW = set('it him her man god sun sea way war ill bad old new dry low hot wet fat ate ran sat lay cut hit dug dog put see set cry eye ear arm leg day run lie die sky air oil egg ink fly cow ox ape bow tie sew dye mix rub dig ask beg owe pay buy sow eat lot top end'.split())
SUBJ_LINE = False
def senses(txt, lim=2):
    """First definition(s) in the text -> at most `lim` short senses."""
    c = txt[:3000].replace('[', ' ').replace(']', ' ')
    c = re.sub(r'\x0b.*?\x0c', '', c, flags=re.S)
    c = re.sub(r'[\x02\x03\u2063\u2197↗*]', '', c)
    for _ in range(3): c = re.sub(r'\([^()]*\)', '', c)
    c = re.sub(r'\b(?:aor|inf\. ?n|pl|syn|q\. ?v|i\. ?q|i\. ?e|accord\. to|fem|dual|dim|n\. un|part\. n|pass|app|as also|namely|like)\.?(?=[\s,;]|$)', ' ; ', c)
    out = []
    for seg in re.split(r'[;:\n]|\.\s|\s--\s', c):
        seg = re.sub(r'\s+', ' ', seg).strip(' ,.')
        if not seg: continue
        m = EN.search(seg)
        if not m: continue
        x = m.group(0).strip(' ,.&c')
        x = re.sub(r'\s*,\s*(?:or|and)\s+', ', ', x); x = re.sub(r'\s+', ' ', x).strip(' ,')
        for _ in range(3): x = re.sub(r',?\s*\b(?:or|and|as|of|to|in|by|with|from|for|the|a|an|his|her|its|their|on|at|upon|into)$', '', x).strip(' ,')
        lw = x.split()[-1] if x.split() else ''
        if len(lw) < 4 and lw.islower() and lw not in OKW: continue
        if len(x) < 4 or JUNK.match(x) or not re.search(r'[a-z]{3}', x): continue
        if re.search(r'\d|\bsays?\b|observes|complement|disallowed|\bMF\b|\bEyn\b|\bwife\b|\bKur\b|&c|\bthee\b|\bthou\b|\bthy\b|Mo.allakah|\bshall\b|\bwill\b|archangel|\bverse\b|\bpoet\b|trad', x): continue
        if out and (x.startswith(out[0][:12]) or len(x.split()[-1]) < 3): continue
        if lim == 1 and not re.match(r'(?:He|She|It|They)\b', x) and SUBJ_LINE: pass
        if out and not re.match(r'(?:He|She|It|They)\b|[a-z]', x): continue
        if len(x) > 56: x = x[:54].rsplit(' ', 1)[0].rstrip(',') + '…'
        if x not in out: out.append(x)
        if len(out) == lim: break
    if not out: return ''
    if lim == 1: return out[0]
    return '; '.join(out) if len(out) > 1 and len(out[0]) + len(out[1]) < 70 else out[0]

def senses_all(txt, n=6):
    """One short sense from each Lane paragraph (= numbered meaning)."""
    out = []
    for line in re.split(r'\n|\s--\s--\s', txt[:12000]):
        x = senses(line, 1)
        if x and x not in out: out.append(x)
        if len(out) == n: break
    return '; '.join(out)

by = {}
for e in L:
    m = re.match(r'(?:\x02([IVX]+)\x03 )?\x0b√ (\S+)\x0c\n?', e[1])
    if m: by.setdefault(m.group(2), []).append((e[0], e[1][m.end():], m.group(1) or ''))

def is_verb(w):
    b = DIAC.sub('', w)
    return w.endswith('َ') and len(b) <= 6 and not b.startswith('ال')

res, miss = {}, []
for r in roots:
    E = by.get(r, [])
    rv = A['r'].get(r, '')
    RN = {'I':1,'II':2,'III':3,'IV':4,'V':5,'VI':6,'VII':7,'VIII':8,'IX':9,'X':10,'XI':11,'XII':12}
    order = sorted(E, key=lambda x: (0 if x[2] == 'I' else 1 if x[0] == rv else 2 if x[2] else 3 if is_verb(x[0]) else 4, RN.get(x[2], 99)))
    g = ''
    for w, t, fm in order:
        x = senses_all(t)
        if x:
            g = x if fm == 'I' or w == rv else f'{w} {x}'
            break
    if not g and rv and HW.get(rv):
        x = senses_all(HW[rv])
        if x: g = x
    if g:
        from infinitive import convert
        res[r] = convert(g)
    else: miss.append(r)

json.dump(res, open(f'{D}/lem/ar-rg.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
print(len(roots), 'roots;', len(res), 'glossed;', len(miss), 'without', file=sys.stderr)
