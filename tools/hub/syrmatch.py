#!/usr/bin/env python3
"""Match Hübschmann's Syriac sources (printed in Hebrew square script + transliteration)
to Brockelmann headwords. Usage: python3 hubsyr3.py hub3.json brk.json out.json"""
import json, re, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from syrlib import syskel, latskels, syr_form, LATSTOP

HE2SY = dict(zip('אבגדהוזחטיכךלמםנןסעפףצץקרשת',
                 'ܐܒܓܕܗܘܙܚܛܝܟܟܠܡܡܢܢܣܥܦܦܨܨܩܪܫܬ'))

import itertools
CONF = {'ܪ': ['ܪ', 'ܘ', 'ܕ'], 'ܟ': ['ܟ', 'ܢ', 'ܒ'], 'ܗ': ['ܗ', 'ܚ', 'ܬ'], 'ܛ': ['ܛ', 'ܬ'],
        'ܬ': ['ܬ', 'ܛ', 'ܚ'], 'ܕ': ['ܕ', 'ܪ'], 'ܒ': ['ܒ', 'ܟ'], 'ܣ': ['ܣ', 'ܡ'], 'ܝ': ['ܝ', 'ܘ']}
def script_variants(sy):
    alts = [CONF.get(c, [c]) for c in sy]
    out = set()
    n = 1
    for a in alts: n *= len(a)
    if n > 300: return {syskel(sy)}
    for comb in itertools.product(*alts):
        k = syskel(''.join(comb))
        if len(k) >= 2: out.add(k)
    return out

def heb_form(eq):
    m = re.match(r'syr\.\s+(.{0,40})', eq)
    if not m: return None
    for t in m.group(1).split()[:3]:
        h = ''.join(c for c in t if c in HE2SY)
        if len(h) >= 2:
            return ''.join(HE2SY[c] for c in h)
    return None

def main(hubp, brkp, outp):
    H = json.load(open(hubp)); B = json.load(open(brkp))['entries']
    idx = {}
    for hw, txt in B:
        idx.setdefault(syskel(hw), []).append((hw, txt))
    res = []
    for e in H:
        if e['sec'] not in ('SW', 'SN'): continue
        sy = heb_form(e['eq']); lt = syr_form(e['eq'])
        gl = set(w.lower() for w in re.findall(r'[A-Za-z]{4,}', e['raw'])) - LATSTOP
        cand = {}
        keys = set()
        if sy:
            for v in script_variants(sy): keys.add(('script', v))
        if lt:
            for k in latskels(lt): keys.add(('translit', k))
        for how, k in keys:
            for hw, txt in idx.get(k, []):
                tw = set(w.lower() for w in re.findall(r'[A-Za-z]{4,}', txt))
                sh = sorted(gl & tw - {'hebr', 'arab', 'zdmg', 'aram', 'pers', 'fraenkel'})
                pm = re.search(r'p\. (\d+)', txt)
                c = cand.setdefault(hw, dict(hw=hw, page=int(pm.group(1)) if pm else None,
                                            via=set(), shared=sh))
                c['via'].add(how)
        cs = list(cand.values())
        for c in cs:
            c['score'] = 2 * len(c['shared']) + (2 if 'script' in c['via'] else 0) + (1 if 'translit' in c['via'] else 0)
            c['via'] = sorted(c['via'])
        cs.sort(key=lambda c: -c['score'])
        conf = 'high' if cs and cs[0]['shared'] and len(cs[0]['via']) == 2 else \
               'medium' if cs and (cs[0]['shared'] or len(cs[0]['via']) == 2) else \
               'low' if cs else 'none'
        res.append(dict(sec=e['sec'], n=e['n'], page=e['page'], pdf_page=e['pdf_page'],
                        arm=e['arm'], tr=e['tr'], gloss=e['gloss'], syr_script=sy,
                        syr_translit=lt, conf=conf, cands=cs[:4], raw=e['raw'][:500]))
    json.dump(res, open(outp, 'w'), ensure_ascii=False, indent=1)
    from collections import Counter
    print(len(res), Counter(r['conf'] for r in res))

if __name__ == '__main__':
    main(*sys.argv[1:4])
