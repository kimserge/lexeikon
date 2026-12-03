#!/usr/bin/env python3
"""Brockelmann, Lexicon Syriacum (b-brk): export data/brk-struct.json (tools/brk/build.py) to RDF
Turtle, OntoLex-Lemon as tools/kun/rdf.py, tools/tch/rdf.py and tools/psm/rdf.py.

usage: python3 tools/brk/rdf.py [--out data/lod/brk.ttl]

Model
  lime:Lexicon <…/brk>                      lime:language "syc"; Latin glosses
  ontolex:LexicalEntry <…/brk/e/{key}>      headword @syc, page, lexinfo pos and gender, brk:label;
                                            brk:vowelClass (a/e/o of the imperfect); homonymous roots
                                            of the book (I, II, III) keep their number in the key (ܫܥܠ-1)
    ontolex:otherForm                       forms of the header (pl. …)
  ontolex:LexicalSense <…/s{n}>             senses of the book in order: s1, s2 … (s0 = one sense);
                                            verbal stems: s-Pa, s-Etpa-2 … with brk:stem;
                                            skos:definition @la (gloss without its loci);
                                            frac:attestation [ frac:locus "Gn 27₁₁" ] for each locus
  ety:Etymology                             the book's parenthesis (etymology, cognates, grammar) as
                                            rdfs:comment
  skos:note                                 notes of the book ((cont. p.), … leg. …)
  brk:scan                                  <…/data/brk-scan/bNNNN.webp#xywh=…> (pixels of the 1200-px webp)
"""
import json, re, sys, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/brk'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix frac: <http://www.w3.org/ns/lemon/frac#> .
@prefix ety: <http://lari-datasets.ilc.cnr.it/lemonEty#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix brk: <""" + BASE + """/vocab#> .

"""
FORM = {'pl.': [('number', 'plural')], 'f.': [('gender', 'feminine')], 'm.': [('gender', 'masculine')]}


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    return f'"{s}"' + (f'@{lang}' if lang else '')


def key(hw):
    m = re.match(r'^(\d+)\.(.*)$', hw)
    return ((m.group(2) + '-' + m.group(1)) if m else hw).replace(' ', '_').replace('/', '_')


def close(lines):
    lines[-1] = lines[-1].rstrip(' ;') + ' .'
    return '\n'.join(lines) + '\n'


def scan_iri(s):
    pg, _, box = s.partition(':')
    x1, y1, x2, y2 = [int(v) * 1.2 for v in box.split(',')]
    return f'<{SITE}/data/brk-scan/{pg}.webp#xywh={round(x1)},{round(y1)},{round(x2 - x1)},{round(y2 - y1)}>'


def entry_ttl(e, keys, index):
    k = keys[id(e)]
    E = f'<{BASE}/e/{k}>'
    t = [f'{E} a ontolex:LexicalEntry ;',
         f'  rdfs:label {lit(e["lemma"], "syc")} ;',
         f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(e["lemma"], "syc")}'
         + (f' , {lit(e["vocalized"], "syc")}' if e.get('vocalized') else '') + ' ] ;',
         f'  dct:bibliographicCitation {lit("Brockelmann 1928, p. " + "–".join(str(p) for p in sorted(set(e["page"]))))} ;']
    t += [f'  lexinfo:partOfSpeech lexinfo:{p} ;' for p in e.get('pos', [])]
    t += [f'  lexinfo:gender lexinfo:{g} ;' for g in e.get('gender', [])]
    t += [f'  brk:label {lit(x)} ;' for x in e.get('labels', [])]
    if e.get('vowelClass'):
        t.append(f'  brk:vowelClass {lit(e["vowelClass"])} ;')
    t += [f'  skos:note {lit(n, "la")} ;' for n in e.get('notes', [])]
    for x in dict.fromkeys(e.get('xrefs', [])):            # ↗ id. / i. q. / leg. / cf.
        t.append(f'  rdfs:seeAlso <{BASE}/e/{index[x]}> ;' if x in index else f'  brk:xref {lit(x, "syc")} ;')
    t += [f'  brk:scan {scan_iri(s)} ;' for s in e.get('scan', [])]
    body = []
    for i, f in enumerate(e.get('forms', []), 1):
        F = f'<{BASE}/e/{k}/f{i}>'
        t.append(f'  ontolex:otherForm {F} ;')
        body.append(close([f'{F} a ontolex:Form ;', f'  ontolex:writtenRep {lit(f["syr"], "syc")} ;', f'  brk:label {lit(f["label"])} ;']
                          + [f'  lexinfo:{p} lexinfo:{v} ;' for p, v in FORM.get(f['label'], [])]))
    if e.get('etym'):
        Y = f'<{BASE}/e/{k}/ety>'
        t.append(f'  ety:etymology {Y} ;')
        body.append(close([f'{Y} a ety:Etymology ;', f'  rdfs:comment {lit(e["etym"])} ;']))
    seen = set()
    for s in e['senses']:
        sid = ('s-' + re.sub(r'[^A-Za-zŠš]', '', s['stem'])) if s['stem'] else 's'
        sid += ('-' + s['n']) if s['n'] != '0' else ('0' if not s['stem'] else '')
        while sid in seen:
            sid += 'b'
        seen.add(sid)
        S = f'<{BASE}/e/{k}/{sid}>'
        t.append(f'  ontolex:sense {S} ;')
        st = [f'{S} a ontolex:LexicalSense ;']
        if s['def']:
            st.append(f'  skos:definition {lit(s["def"], "la")} ;')
        if s['stem']:
            st.append(f'  brk:stem {lit(s["stem"])} ;')
        if s['n'] != '0':
            st.append(f'  brk:senseNumber {lit(s["n"])} ;')
        if s.get('sub'):                                    # 1a is a sub-sense of 1
            par = re.sub(r'[a-h]$', '', sid)
            st.append(f'  brk:subSenseOf <{BASE}/e/{k}/{par}> ;')
        for cx in s.get('cx', []):                          # s. ܒ / s. ܢܦܫܗ et abs.: sequente
            st.append(f'  brk:construction {lit("s. " + cx["governs"], "syc")} ;')
            st.append(f'  brk:governs {lit(cx["governs"], "syc")} ;')
            if cx['absolute']:
                st.append('  brk:alsoAbsolute true ;')
        st += [f'  frac:attestation [ a frac:Attestation ; frac:locus {lit(x)} ] ;' for x in s['loci']]
        body.append(close(st))
    return close(t) + ''.join(body)


def main(argv):
    out = os.path.join(ROOT, 'data', 'lod', 'brk.ttl')
    if '--out' in argv:
        out = argv[argv.index('--out') + 1]
    S = json.load(open(os.path.join(ROOT, 'data', 'brk-struct.json'), encoding='utf-8'))
    keys, used = {}, {}
    for e in S:                         # same headword twice (two pages, homographs): -2, -3 …
        k = key(e['hw']); used[k] = used.get(k, 0) + 1
        keys[id(e)] = k if used[k] == 1 else f'{k}-p{e["page"][0]}' + ('' if used[k] == 2 else f'-{used[k]}')
    index = {}
    for e in S:
        index.setdefault(e['lemma'], keys[id(e)])
    head = [f'<{BASE}> a lime:Lexicon ;', '  lime:language "syc" ;',
            '  dct:language <http://lexvo.org/id/iso639-3/syc> , <http://lexvo.org/id/iso639-3/lat> ;',
            '  dct:title "Lexicon Syriacum"@la ;', '  dct:creator "Carl Brockelmann" ;',
            '  dct:publisher "Halle: Max Niemeyer, 1928 (editio secunda)" ;', '  dct:source "OCR LexEikôn" ;',
            f'  lime:lexicalEntries {len(S)} ;']
    head += [f'  lime:entry <{BASE}/e/{keys[id(e)]}> ;' for e in S]
    txt = PFX + close(head) + '\n' + '\n'.join(entry_ttl(e, keys, index) for e in S)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(txt)
    print(f'{len(S)} entries -> {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main(sys.argv[1:])
