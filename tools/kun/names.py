"""Künzle II, pp. 695-698: list of place/person names (ON/PN) and adjectives of origin.
Parses tools/kun/names.txt and matches each item to a headword of data/kun.json.

usage: python3 tools/kun/names.py            -> report (matched / unmatched)
       import names; names.load() -> {headword: 'ON'|'PN'|'ETH'}
"""
import json, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(__file__))
import build

HERE = os.path.dirname(__file__)
# spelling of the list differs from the lexicon headword
ALIAS = {"Gołgat'a": "Gołgot'a", "T'eop'iłē": "T'eop'iłos", "Ṙowp'as": "Ṙowp'os", "Dałmanown-": "Dałmanowne"}


def nkey(s):
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c) and c not in '՛՜՞')
    s = re.sub(r'^\d+\.', '', s)
    return s.replace('օ', 'աւ').lower()


def lkey(s):
    s = nkey(s).replace('[', '').replace(']', '').replace('է', 'ե').replace('ւ', '')
    return re.sub(r'յ$', '', s)


def items():
    page = None
    for ln in open(os.path.join(HERE, 'names.txt'), encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'):
            continue
        if ln.startswith('@p '):
            page = int(ln[3:])
            continue
        br = ln.startswith('[')
        body = ln.strip('[]')
        tag = None
        m = re.search(r':?\s*(ON|PN)\b', body)
        if m and not br:
            tag = m.group(1)
        elif re.search(r"-c'w(?:oc'|oy)", body) or re.match(r"[^,]*(?:ac'i|ec'i)\b", body):
            tag = 'ETH'
        if '↗' in body.split(',')[0] and not tag:
            tag = 'XREF'
        main = re.split(r'\s*:|\s-\s|\s\(|\s\[|\s*↗|\sM:|\snur\b', body)[0]
        if re.match(r'[~Α-ω]', main):
            continue
        cands, tail = [], []
        for tok in main.split(','):
            tok = tok.strip().rstrip('.').strip()
            if not tok or tok.startswith('-') or ' ' in tok or '.' in tok:
                continue
            if tok.endswith('-'):
                tail.append(ALIAS.get(tok, tok))
                continue
            for v in tok.split('/'):
                v = v.strip()
                if not v or v.startswith('-'):
                    continue
                opts = {re.sub(r'\(([^)]*)\)', '', v), re.sub(r'\(([^)]*)\)', r'\1', v)}
                cands += sorted(opts) + [ALIAS[v] for v in opts if v in ALIAS]
        cands += tail
        if not cands:
            continue
        yield {'line': ln, 'page': page, 'tag': tag, 'bracket': br,
               'cands': [build.tr(c) for c in cands]}


def load(entries=None):
    if entries is None:
        entries = json.load(open(os.path.join(HERE, '../../data/kun.json')))['entries']
    out = {}
    for it in items():
        if it['tag'] in ('ON', 'PN', 'ETH'):
            hw = match(it, entries)
            if hw:
                out.setdefault(hw, it['tag'])
    return out


_IDX = {}


def match(it, entries):
    k = id(entries)
    if k not in _IDX:
        a, b = {}, {}
        for e in entries:
            a.setdefault(nkey(e[0]), e[0])
            b.setdefault(lkey(e[0]), e[0])
        _IDX[k] = (a, b)
    a, b = _IDX[k]
    for c in it['cands']:
        if nkey(c) in a:
            return a[nkey(c)]
    for c in it['cands']:
        if lkey(c) in b:
            return b[lkey(c)]
    return None


def main():
    E = json.load(open(os.path.join(HERE, '../../data/kun.json')))['entries']
    miss = []
    n = 0
    for it in items():
        hit = match(it, E)
        n += 1
        if not hit:
            miss.append(it)
    tags = load(E)
    print(f'{n} items, {n - len(miss)} matched, {len(miss)} unmatched; tagged: '
          + ', '.join(f'{t}={sum(1 for v in tags.values() if v == t)}' for t in ('ON', 'PN', 'ETH')))
    for it in miss:
        print(f"  p.{it['page']} {it['tag'] or '-':4} {' / '.join(it['cands'])}   <- {it['line']}")


if __name__ == '__main__':
    main()
