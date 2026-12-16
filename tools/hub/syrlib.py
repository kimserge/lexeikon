#!/usr/bin/env python3
"""Match Hübschmann's Syriac loanword sources to Brockelmann headwords (internal draft).
Usage: python3 hubsyr.py hub.json brk.json out.json"""
import json, re, sys, itertools, unicodedata

SY = {'ܐ': '', 'ܒ': 'B', 'ܓ': 'G', 'ܕ': 'D', 'ܗ': '', 'ܘ': '', 'ܙ': 'Z', 'ܚ': 'H',
      'ܛ': 'T', 'ܝ': '', 'ܟ': 'K', 'ܠ': 'L', 'ܡ': 'M', 'ܢ': 'N', 'ܣ': 'S', 'ܥ': '',
      'ܦ': 'P', 'ܨ': 'C', 'ܩ': 'Q', 'ܪ': 'R', 'ܫ': 'S', 'ܬ': 'T', 'ܖ': 'R'}
# Hübschmann transliteration (after OCR) -> alternatives
LT = {'b': ['B'], 'w': ['B', ''], 'v': ['B'], 'g': ['G'], 'y': ['G', ''], 'γ': ['G'],
      'd': ['D'], 'δ': ['D'], 'h': ['', 'H'], 'z': ['Z', 'H'], 'ḥ': ['H'], 'x': ['K', 'H'],
      'χ': ['K', 'H'], 't': ['T'], 'ṭ': ['T'], '3': ['T'], '9': ['T'], 'θ': ['T'],
      'ϑ': ['T'], 'k': ['K', 'Q'], 'q': ['Q'], 'l': ['L'], 'm': ['M'], 'n': ['N'],
      's': ['S', 'C'], 'ṣ': ['C'], 'š': ['S'], '$': ['S'], 'p': ['P'], 'f': ['P'],
      'r': ['R'], 'c': ['C', 'S'], 'j': ['G'], "'": [''], '‘': [''], '’': ['']}

def syskel(hw):
    s = ''.join(SY.get(c, '') for c in hw)
    s = re.sub(r'(.)\1', r'\1', s)
    return s

def latskels(w):
    w = unicodedata.normalize('NFC', w.lower())
    w = re.sub(r'[aeiouäöüāēīōūáéíóúàèìòùıãõ]', '', w)
    alts = []
    for c in w:
        if c in LT: alts.append(LT[c])
    out = set()
    if len(alts) > 9: return out
    for comb in itertools.product(*alts):
        s = re.sub(r'(.)\1', r'\1', ''.join(comb))
        if len(s) >= 2: out.add(s)
    return out

def syr_form(eq):
    # tokens after 'syr.'; choose the first token that looks like a transliteration
    m = re.match(r'syr\.\s+(.*)', eq)
    if not m: return None
    toks = m.group(1).split()
    for t in toks[:5]:
        t2 = t.strip(',;:()"“‘\'’')
        if re.fullmatch(r"[a-zäöüāēīōūšžǰθϑγδχḥṭṣ$39àáãéíóúı()'\-]{3,}", t2) and re.search(r'[aeiouäöüāēīōūãáàéíóúı]', t2):
            if t2 in ('oder', 'aus', 'und', 'nach', 'vgl', 'stat', 'abs', 'constr'): continue
            return t2.replace('(', '').replace(')', '')
    return None

LATSTOP = set('et in est de cum ad a ab ex non ut per sive vel'.split())

def main(hubp, brkp, outp):
    H = json.load(open(hubp))
    B = json.load(open(brkp))['entries']
    idx = {}
    for hw, txt in B:
        k = syskel(hw)
        idx.setdefault(k, []).append((hw, txt))
    res = []
    for e in H:
        if e['sec'] not in ('SW', 'SN'): continue
        sf = syr_form(e['eq'])
        r = dict(sec=e['sec'], n=e['n'], page=e['page'], arm=e['arm'], syr=sf,
                 gloss=e['gloss'], cands=[])
        if sf:
            gl = set(w.lower() for w in re.findall(r'[A-Za-z]{4,}', e['raw'])) - LATSTOP
            seen = set()
            for sk in latskels(sf):
                for hw, txt in idx.get(sk, []):
                    if hw in seen: continue
                    seen.add(hw)
                    tw = set(w.lower() for w in re.findall(r'[A-Za-z]{4,}', txt))
                    score = len(gl & tw)
                    pm = re.search(r'p\. (\d+)', txt)
                    r['cands'].append(dict(hw=hw, page=int(pm.group(1)) if pm else None,
                                           shared=sorted(gl & tw)[:6], score=score))
            r['cands'].sort(key=lambda c: -c['score'])
            r['cands'] = r['cands'][:5]
        res.append(r)
    json.dump(res, open(outp, 'w'), ensure_ascii=False, indent=1)
    n = sum(1 for r in res if r['cands'])
    g = sum(1 for r in res if r['cands'] and r['cands'][0]['score'] > 0)
    print(len(res), 'with syr form', sum(1 for r in res if r['syr']), 'cands', n, 'gloss-confirmed', g)

if __name__ == '__main__':
    main(*sys.argv[1:4])
