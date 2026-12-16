#!/usr/bin/env python3
"""Hübschmann, Armenische Etymologie (b-hub): data/hub-struct.json -> data/lod/hub.ttl
OntoLex-Lemon + lemonEty, as tools/brk/rdf.py.

  ontolex:LexicalEntry <…/hub/e/{sec}{n}>   headword @xcl (Classical Armenian), Hübschmann's
                                            transliteration (hub:transliteration), German gloss
                                            as skos:definition @de, section and number, page, scan
  ety:Etymology <…/ety>                     the article's equation (= syr./np./gr. …) as rdfs:comment;
                                            hub:sourceLanguage; for Syriac sources matched to
                                            Brockelmann: ety:etySource <…/lod/brk/e/{key}>
usage: python3 tools/hub/rdf.py
"""
import json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'brk'))
from rdf import lit, close, key as brkkey
SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/hub'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix ety: <http://lari-datasets.ilc.cnr.it/lemonEty#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix hub: <""" + BASE + """/vocab#> .

"""
LANG = {'pers': 'Persian', 'npers/arab': 'New Persian / Arabic', 'syr': 'Syriac', 'gr': 'Greek',
        'fr': 'French', '?': 'uncertain', 'arm': 'Armenian (inherited)'}
SRC = {'PN': 'pers', 'PW': 'pers', 'NA': 'npers/arab', 'SN': 'syr', 'SW': 'syr', 'GN': 'gr',
       'GW': 'gr', 'FR': 'fr', 'UN': '?', 'EA': 'arm'}


def scan_iri(s):
    pg, _, box = s.partition(':')
    x1, y1, x2, y2 = [int(v) * 1.2 for v in box.split(',')]
    return f'<{SITE}/data/hub-scan/{pg}.webp#xywh={round(x1)},{round(y1)},{round(x2 - x1)},{round(y2 - y1)}>'


def main():
    S = json.load(open(os.path.join(ROOT, 'data', 'hub-struct.json'), encoding='utf-8'))
    B = json.load(open(os.path.join(ROOT, 'data', 'brk-struct.json'), encoding='utf-8'))
    bk, used, bidx = {}, {}, {}
    for e in B:                                  # same keys as tools/brk/rdf.py
        k = brkkey(e['hw']); used[k] = used.get(k, 0) + 1
        kk = k if used[k] == 1 else f'{k}-p{e["page"][0]}' + ('' if used[k] == 2 else f'-{used[k]}')
        bidx.setdefault(e['lemma'], kk); bidx.setdefault(e['hw'], kk)
    out = []; ids = []
    for e in S:
        k = f'{e["sec"]}{e["n"]}'
        if k in ids: k += f'-p{e["page"]}'
        ids.append(k)
        E = f'<{BASE}/e/{k}>'
        lang = 'xcl' if re.search('[Ա-֏]', e['hw']) else 'xcl-Latn'
        t = [f'{E} a ontolex:LexicalEntry ;', f'  rdfs:label {lit(e["hw"], lang)} ;',
             f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(e["hw"], lang)} ] ;',
             f'  dct:bibliographicCitation {lit("Hübschmann 1897, p. %s, %s Nr. %s" % (e["page"], e["sec"], e["n"]))} ;',
             f'  hub:section {lit(e["sec"])} ;', f'  hub:number {e["n"]} ;']
        if e.get('tr'): t.append(f'  hub:transliteration {lit(e["tr"])} ;')
        if e['hw_status'] != 'lex': t.append(f'  hub:headwordStatus {lit(e["hw_status"])} ;')
        if e.get('gloss'):
            t.append(f'  ontolex:sense [ a ontolex:LexicalSense ; skos:definition {lit(e["gloss"], "de")} ] ;')
        t += [f'  hub:scan {scan_iri(s)} ;' for s in e.get('scan', [])]
        Y = f'<{BASE}/e/{k}/ety>'
        t.append(f'  ety:etymology {Y} ;')
        y = [f'{Y} a ety:Etymology ;', f'  hub:sourceLanguage {lit(LANG[SRC[e["sec"]]], "en")} ;']
        if e.get('eq'): y.append(f'  rdfs:comment {lit(e["eq"])} ;')
        if e.get('brk'):
            y.append(f'  ety:etySource <{SITE}/lod/brk/e/{bidx[e["brk"]]}> ;' if e['brk'] in bidx
                     else f'  hub:syriacSource {lit(e["brk"], "syc")} ;')
        out.append(close(t) + close(y))
    head = [f'<{BASE}> a lime:Lexicon ;', '  lime:language "xcl" ;',
            '  dct:language <http://lexvo.org/id/iso639-3/xcl> , <http://lexvo.org/id/iso639-3/deu> ;',
            '  dct:title "Armenische Grammatik. I. Theil: Armenische Etymologie"@de ;',
            '  dct:creator "Heinrich Hübschmann" ;', '  dct:publisher "Leipzig: Breitkopf & Härtel, 1897" ;',
            '  dct:source "OCR LexEikôn (Tesseract, scan archive.org/details/ArmenischeGrammatik)" ;',
            '  dct:license <https://creativecommons.org/publicdomain/mark/1.0/> ;',
            f'  lime:lexicalEntries {len(S)} ;'] + [f'  lime:entry <{BASE}/e/{k}> ;' for k in ids]
    open(os.path.join(ROOT, 'data', 'lod', 'hub.ttl'), 'w', encoding='utf-8').write(PFX + close(head) + '\n' + '\n'.join(out))
    print(len(S), 'entries -> data/lod/hub.ttl;', sum(1 for e in S if e.get('brk')), 'linked to Brockelmann')


if __name__ == '__main__':
    main()
