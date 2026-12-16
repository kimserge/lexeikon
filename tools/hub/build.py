"""Hübschmann, Armenische Grammatik I: Armenische Etymologie (Leipzig 1897)
-> data/hub.json (Armenian headwords), data/lod/hub.ttl via rdf.py

Sources (tools/hub/src):
  entries.json  parsed OCR entries (tools/hub/parse.py output, one object per numbered article)
  lines/pNNNN.json  line boxes of PDF page NNNN [[top,bottom,left,right,text],...] + width
  syr.json      Syriac sources matched to Brockelmann (tools/hub/syrmatch.py), conf high/medium kept
Scan: data/hub-scan/hNNNN.webp (NNNN = PDF page of the archive.org copy; printed page = PDF - 24)

usage: python3 tools/hub/parse.py tools/hub/src/ocr tools/hub/src/entries.json
       python3 tools/hub/syrmatch.py tools/hub/src/entries.json data/brk.json tools/hub/src/syr.json
       python3 tools/hub/build.py
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
from hwfix import Fixer, tr2arm
from card import card

SEC = {'PN': 'Persische Namen', 'PW': 'Persische Wörter', 'NA': 'Neupersische und arabische Wörter',
       'SN': 'Syrische Namen', 'SW': 'Syrische Wörter', 'GN': 'Griechische Namen',
       'GW': 'Griechische Wörter', 'FR': 'Französische Wörter', 'UN': 'Lehnwörter unsicherer Herkunft',
       'EA': 'Echtarmenische Wörter'}
SECRU = {'PN': 'персидские имена', 'PW': 'персидские слова', 'NA': 'новоперсидские и арабские слова',
         'SN': 'сирийские имена', 'SW': 'сирийские слова', 'GN': 'греческие имена',
         'GW': 'греческие слова', 'FR': 'французские слова', 'UN': 'заимствования неясного происхождения',
         'EA': 'исконно армянские слова'}
OFF = 24


def clean(t):
    t = re.sub(r'(\w)- (?=[a-zäöüß])', r'\1', t)      # line-end hyphenation
    t = re.sub(r'\s+', ' ', t).strip()
    return t


def split_eq(t):
    """main text / equations: break before '= syr.' '= np.' etc. and before '— ' clauses"""
    parts = re.split(r'\s(?==+\s?(?:syr|phl|pers|np|gr|arab|ap|zd|skr|lat|aw|mp|hebr|aram)\.)', t)
    return [p.strip() for p in parts if p.strip()]


def boxes(pdfp):
    f = os.path.join(HERE, 'src', 'lines', 'p%04d.json' % pdfp)
    if not os.path.exists(f):
        return None
    return json.load(open(f))


def frag(e, nxt):
    """scan fragment(s) for entry e: from its first line to the next entry's first line"""
    B = boxes(e['pdf_page'])
    if not B: return ''
    W = B['w']; L = B['lines']
    def find(n, page_lines):
        for i, l in enumerate(page_lines):
            if re.match(r'^[\[(]?%d\s*[.,]' % n, l[4]):
                return i
        return None
    i = find(e['n_ocr'], L)
    if i is None: return ''
    segs = []
    x0 = min(l[2] for l in L[1:]) if len(L) > 1 else 0
    x1 = max(l[3] for l in L[1:]) if len(L) > 1 else W
    j = None
    if nxt and nxt['pdf_page'] == e['pdf_page']:
        j = find(nxt['n_ocr'], L)
    y0 = L[i][0] - 6
    y1 = (L[j][0] - 4) if j is not None and j > i else max(l[1] for l in L) + 6
    pm = lambda v: max(0, int(round(v * 1000 / W)))
    segs.append('h%04d:%d,%d,%d,%d' % (e['pdf_page'], pm(x0 - 8), pm(y0), pm(x1 + 8), pm(y1)))
    if nxt and nxt['pdf_page'] == e['pdf_page'] + 1:
        B2 = boxes(nxt['pdf_page'])
        if B2:
            L2 = B2['lines']; k = find(nxt['n_ocr'], L2)
            if k is not None and k > 1:
                top = L2[1][0] - 6; bot = L2[k][0] - 4
                segs.append('h%04d:%d,%d,%d,%d' % (nxt['pdf_page'], pm(x0 - 8), pm(top), pm(x1 + 8), pm(bot)))
    return ';'.join(segs)


GER = set('der die das des dem den ein eine und oder aus bei mit von zu im in ist auch nur für nach'.split())


def trtok(raw):
    """Hübschmann's transliteration: the word before the first gloss quote or parenthesis"""
    toks = raw.split()
    for j, t in enumerate(toks[:6]):
        if j and t[:1] in '"\'‘“*„(':
            return toks[j - 1].strip(',;:')
    return toks[1].strip(',;:') if len(toks) > 1 else ''


def main():
    E = json.load(open(os.path.join(HERE, 'src', 'entries.json')))
    S = {(r['sec'], r['n']): r for r in json.load(open(os.path.join(HERE, 'src', 'syr.json')))}
    F = Fixer(json.load(open(os.path.join(HERE, 'src', 'armlex.json'))))
    import card as C
    import abbr as AB
    C.ABBRS = AB.parse(os.path.join(HERE, 'src', 'ocr1'))   # the list reads best in pass 1
    C.SRCW = {k for k in C.ABBRS if not k.endswith('.') and ' ' not in k and len(k) > 3}
    C.ARMW = (tr2arm, F.W, set(json.load(open(os.path.join(HERE, 'src', 'german.json')))))
    out = []; struct = []
    for k, e in enumerate(E):
        nxt = E[k + 1] if k + 1 < len(E) else None
        hw, st = F.fix(e['arm'], e['tr'])
        t = trtok(e['raw']) if not e['arm'] else (e['tr'] or '')
        cap = t[:1].isupper()
        a, found = tr2arm(t.lower(), F.W) if t and t.lower() not in GER else (None, False)
        if a and cap: a = a[:1].upper() + a[1:]
        if st == 'ocr' and found:                 # OCR form unknown, transliteration gives a known word
            hw, st = a, 'tr-lex'
        if len(hw) < 2:
            if a and (found or len(a) >= 3):
                hw, st = a, ('tr-lex' if found else 'tr-gen')
            else:
                continue
        s = S.get((e['sec'], e['n']))
        bm = s['cands'][0] if s and s['conf'] in ('high', 'medium') and s['cands'] else None
        lines = card(hw, e['raw'], bm['hw'] if bm else None, bm.get('page') if bm else None, t if not e['arm'] else None)
        page = e['page'] if e['page'] else e['pdf_page'] - OFF
        fr = frag(e, nxt)
        loc = '\x0bp. %d\x0c' % page + ('\x12' + fr + '\x13' if fr else '')
        lines.append('\x0b%s %d\x0c' % (SEC[e['sec']], e['n']))
        lines.append('')
        lines.append(loc)
        out.append([hw, hw + '\n' + '\n'.join(lines)])
        struct.append(dict(hw=hw, hw_status=st, arm_ocr=e['arm'], tr=e['tr'], sec=e['sec'],
                           n=e['n'], page=page, pdf_page=e['pdf_page'], gloss=e.get('gloss', ''),
                           eq=e.get('eq', ''), scan=[x for x in fr.split(';') if x], text=[l for l in lines if l and not l.startswith('\x0b')], brk=(s['cands'][0]['hw'] if s and s['conf'] in ('high', 'medium') and s['cands'] else None)))
    d = dict(id='b-hub', name='Hübschmann, Armenische Etymologie (1897)', lang='hy', abbr=C.ABBRS, entries=out)
    json.dump(d, open(os.path.join(ROOT, 'data', 'hub.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(struct, open(os.path.join(ROOT, 'data', 'hub-struct.json'), 'w'), ensure_ascii=False, indent=0)
    from collections import Counter
    print(len(out), Counter(x['hw_status'] for x in struct), 'with scan', sum(1 for x in out if '\x12' in x[1]))


if __name__ == '__main__':
    main()
