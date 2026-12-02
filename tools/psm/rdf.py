#!/usr/bin/env python3
"""Payne Smith (b-psm): export data/psm-struct.json (built by tools/psm/build.py)
to RDF Turtle, following OntoLex-Lemon as tools/kun/rdf.py and tools/tch/rdf.py
(core + lexinfo + lime + lexicog + decomp; etymology: lemonEty).

usage: python3 tools/psm/rdf.py [--out data/lod/psm.ttl]

Model
  lime:Lexicon <…/psm>                        lime:language "syc"; English glosses
  ontolex:LexicalEntry <…/psm/e/{key}>        headword (@syc), header, page, lexinfo pos and gender
    ontolex:otherForm <…/f{i}>                forms of the header with the label of the book
                                              (pl. -> lexinfo:number plural, f. -> feminine,
                                              fut./imper./inf./act. part./pass. part. -> lexinfo
                                              tense / mood / voice; the label itself in psm:label)
  ontolex:LexicalSense <…/s{n}>               s0 = sense of the basic stem (Peal) or of the noun;
                                              verbal stems (Ethpe., Pa., Aph. …) are senses s-Pa etc.
                                              with psm:stem and psm:stemForm @syc; skos:definition @en
    lexicog:usageExample                      [ rdf:value "…"@syc ; skos:definition "…"@en ]
  psm:root, rdfs:seeAlso                      rt. ↗ X -> root entry; see ↗ / Derivatives ↗ -> entries
  ety:Etymology                               {{ἀήρ}}, Pers., Ar. … -> ety:Etymon via ety:EtyLink
  psm:scan                                    <…/data/psm-scan/pNNNN.webp#xywh=x,y,w,h> (pixels of the 1200-px webp)
"""
import json, re, sys, os, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SITE = 'https://kimserge.github.io/lexeikon'
LOD = SITE + '/lod'
BASE = LOD + '/psm'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .
@prefix ety: <http://lari-datasets.ilc.cnr.it/lemonEty#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix psm: <""" + BASE + """/vocab#> .

"""
FORM = {'pl.': [('number', 'plural')], 'Pl.': [('number', 'plural')], 'pl. m.': [('number', 'plural'), ('gender', 'masculine')],
        'm. pl.': [('number', 'plural'), ('gender', 'masculine')], 'pl. f.': [('number', 'plural'), ('gender', 'feminine')],
        'f. pl.': [('number', 'plural'), ('gender', 'feminine')], 'f.': [('gender', 'feminine')], 'fem.': [('gender', 'feminine')],
        'm.': [('gender', 'masculine')], 'fut.': [('tense', 'future')], 'imper.': [('verbFormMood', 'imperative')],
        'inf.': [('verbFormMood', 'infinitive')], 'act. part.': [('verbFormMood', 'participle'), ('voice', 'activeVoice')],
        'pass. part.': [('verbFormMood', 'participle'), ('voice', 'passiveVoice')], 'part.': [('verbFormMood', 'participle')],
        'constr. st.': [('construct', 'construct')]}


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    return f'"{s}"' + (f'@{lang}' if lang else '')


def key(hw):
    m = re.match(r'^(\d+)\.(.*)$', hw)
    k = (m.group(2) + '-' + m.group(1)) if m else hw
    return k.replace(' ', '_').replace('/', '_')


def iri(*parts):
    return '<' + BASE + '/e/' + '/'.join(parts) + '>'


def close(lines):
    lines[-1] = lines[-1].rstrip(' ;') + ' .'
    return '\n'.join(lines) + '\n'


def scan_iri(s):
    pg, _, box = s.partition(':')
    x1, y1, x2, y2 = [int(v) * 1.2 for v in box.split(',')]   # thousandths of the width -> px of the 1200-px webp
    return f'<{SITE}/data/psm-scan/p{int(pg):04d}.webp#xywh={round(x1)},{round(y1)},{round(x2 - x1)},{round(y2 - y1)}>'


def entry_ttl(e, index):
    k = key(e['hw'])
    E = iri(k)
    t = [f'{E} a ontolex:LexicalEntry ;',
         f'  rdfs:label {lit(e["lemma"], "syc")} ;',
         f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(e["lemma"], "syc")} ] ;',
         f'  dct:bibliographicCitation {lit("Payne Smith 1903, p. " + "–".join(str(p) for p in sorted(set(e["page"]))))} ;']
    if e.get('header'):
        t.append(f'  psm:header {lit(e["header"], "syc")} ;')
    for p in e.get('pos', []):
        t.append(f'  lexinfo:partOfSpeech lexinfo:{p} ;')
    for g in e.get('gender', []):
        t.append(f'  lexinfo:gender lexinfo:{g} ;')
    for lb in e.get('labels', []):
        t.append(f'  psm:label {lit(lb)} ;')
    body = []
    for i, f in enumerate(e.get('forms', []), 1):
        F = iri(k, f'f{i}')
        t.append(f'  ontolex:otherForm {F} ;')
        ft = [f'{F} a ontolex:Form ;', f'  ontolex:writtenRep {lit(f["syr"], "syc")} ;']
        if f.get('state'):
            ft.append(f'  psm:state {lit(f["state"])} ;')
        if f['label']:
            ft.append(f'  psm:label {lit(f["label"])} ;')
            for p, v in FORM.get(f['label'], []):
                ft.append(f'  lexinfo:{p} lexinfo:{v} ;' if p != 'construct' else '  psm:state "construct" ;')
        body.append(close(ft))
    for x in e.get('xrefs', []):
        for tg in x['targets']:
            T = index.get(tg)
            if x['kind'] == 'root':
                t.append(f'  psm:root {T or lit(tg, "syc")} ;')
            elif T:
                t.append(f'  rdfs:seeAlso {T} ;')
    for s in e.get('scan', []):
        t.append(f'  psm:scan {scan_iri(s)} ;')
    if e.get('etym'):
        Y = iri(k, 'ety')
        t.append(f'  ety:etymology {Y} ;')
        yt = [f'{Y} a ety:Etymology ;']
        for j, y in enumerate(e['etym'], 1):
            if y.get('form'):
                yt.append(f'  ety:hasEtyLink [ a ety:EtyLink ; ety:etySource [ a ety:Etymon ; rdfs:label '
                          f'{lit(y["form"], y["lang"] or None)} ] ; ety:etyTarget {E} ] ;')
            else:
                yt.append(f'  psm:etymLabel {lit(y["abbr"])} ;')
        body.append(close(yt))
    for s in e['senses']:
        sid = 's0' if not s['stem'] else 's-' + re.sub(r'[^A-Za-z]', '', s['stem'])
        S = iri(k, sid)
        t.append(f'  ontolex:sense {S} ;')
        st = [f'{S} a ontolex:LexicalSense ;']
        d = ' '.join(x for x in s['def'] if x).strip()
        if d:
            st.append(f'  skos:definition {lit(d, "en")} ;')
        if s['stem']:
            st.append(f'  psm:stem {lit(s["stem"])} ;')
            if s['form']:
                st.append(f'  psm:stemForm {lit(s["form"], "syc")} ;')
        for lb in s.get('labels', []):
            st.append(f'  psm:label {lit(lb)} ;')
        for c_i, cx in enumerate(s.get('cx', []), 1):    # construction «with ܡܶܢ»: a sense of its own
            C = iri(k, f'{sid}-c{c_i}')
            t.append(f'  ontolex:sense {C} ;')
            ct = [f'{C} a ontolex:LexicalSense ;', f'  skos:definition {lit(cx["en"], "en")} ;',
                  f'  psm:construction {lit(cx["pattern"], "syc")} ;', f'  psm:constructionOf {S} ;']
            ct += [f'  psm:governs {lit(g, "syc")} ;' for g in cx['governs']]
            body.append(close(ct))
        for x in s['ex']:
            st.append(f'  lexicog:usageExample [ rdf:value {lit(x["syr"], "syc")}'
                      + (f' ; skos:definition {lit(x["en"], "en")}' if x['en'] else '') + ' ] ;')
        body.append(close(st))
    return close(t) + ''.join(body)


def main(argv):
    out = os.path.join(ROOT, 'data', 'lod', 'psm.ttl')
    if '--out' in argv:
        out = argv[argv.index('--out') + 1]
    S = json.load(open(os.path.join(ROOT, 'data', 'psm-struct.json'), encoding='utf-8'))
    index = {}
    for e in S:                     # consonantal headword -> first entry (targets of ↗ are unvocalized)
        index.setdefault(re.sub(r'^\d+\.', '', e['hw']), iri(key(e['hw'])))
    head = [f'<{BASE}> a lime:Lexicon ;',
            '  lime:language "syc" ;',
            '  dct:language <http://lexvo.org/id/iso639-3/syc> , <http://lexvo.org/id/iso639-3/eng> ;',
            '  dct:title "A Compendious Syriac Dictionary"@en ;',
            '  dct:creator "J. Payne Smith (Mrs. Margoliouth)" ;',
            '  dct:publisher "Oxford: Clarendon Press, 1903" ;',
            '  dct:source "OCR LexEikôn" ;',
            '  dct:rights "public domain" ;',
            f'  lime:lexicalEntries {len(S)} ;']
    head += [f'  lime:entry {iri(key(e["hw"]))} ;' for e in S]
    txt = PFX + close(head) + '\n' + '\n'.join(entry_ttl(e, index) for e in S)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(txt)
    print(f'{len(S)} entries -> {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main(sys.argv[1:])
