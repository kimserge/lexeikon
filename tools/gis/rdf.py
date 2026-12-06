#!/usr/bin/env python3
"""Gismondi, Glossarium (b-gis): export data/gis-struct.json (built by tools/gis/build.py)
to RDF Turtle, following OntoLex-Lemon as for Tchoubinof (tools/tch/rdf.py) and Payne Smith.

usage: python3 tools/gis/rdf.py [--out data/lod/gis.ttl]

Model
  lime:Lexicon <…/gis>                       lime:language "syc"; glosses in Latin
  ontolex:LexicalEntry <…/gis/e/{key}>       rdfs:label = first Syriac word of the line (vowels of the book);
                                             gis:header (the line as printed), dct:bibliographicCitation
                                             «Gismondi 1900, Glossarium, p. N»; lexinfo pos / gender from labels
    ontolex:canonicalForm                    the first form of the header
    ontolex:otherForm                        other forms of the header with gis:label (pl., f., st. c. …);
                                             «pro» forms: gis:standsFor; a root before «—»: gis:root
  ontolex:LexicalSense <…/s{n}>              skos:definition @la; verbal stems (Ethpe., Aph. …):
                                             gis:stem and gis:stemForm
  lexicog:usageExample                       phrases of the book (rdf:value @syc, gis:translation @la)
  rdfs:seeAlso / gis:xref                    cross references of the book (↗)
  gis:scan                                   <…/data/gis-scan/gNNNN.webp#xywh=…> (page image, 1200 px)
  gis:doubtfulReading true                   the entry contains a reading marked (?Lê)
"""
import json, re, sys, os, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/gis'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix gis: <""" + BASE + """/vocab#> .

"""
NUM = {'pl.': 'plural', 'plur.': 'plural', 'sing.': 'singular'}
GEN = {'f.': 'feminine', 'fem.': 'feminine', 'm.': 'masculine', 'masc.': 'masculine'}


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    return f'"{s}"' + (f'@{lang}' if lang else '')


def keys(S):
    c = collections.Counter(e['hw'] for e in S)
    out = []
    for e in S:
        m = re.match(r'^(\d+)\.(.*)$', e['hw'])
        k = (m.group(2) + '-' + m.group(1)) if m else e['hw']
        if c[e['hw']] > 1:
            k += f"-p{e['page'][0]}"
        out.append(k.replace(' ', '_').replace('/', '_'))
    return out


def scan_iri(fr):
    p, r = fr.split(':')
    x0, y0, x1, y1 = map(int, r.split(','))
    k = 1200 / 1000
    return f'<{SITE}/data/gis-scan/{p}.webp#xywh={round(x0*k)},{round(y0*k)},{round((x1-x0)*k)},{round((y1-y0)*k)}>'


def entry_ttl(e, k, known):
    E = f'<{BASE}/e/{k}>'
    a, b = e['page']
    t = [f'{E} a ontolex:LexicalEntry ;',
         f'  rdfs:label {lit(e["lemma"], "syc")} ;',
         f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(e["lemma"], "syc")} ] ;',
         f'  gis:header {lit(e["header"])} ;',
         f'  dct:bibliographicCitation {lit("Gismondi 1900, Glossarium, p. " + (str(a) if a == b else f"{a}–{b}"))} ;']
    if e.get('n'):
        t.append(f'  gis:homonymNumber {e["n"]} ;')
    for p in e.get('pos', []):
        t.append(f'  lexinfo:partOfSpeech lexinfo:{p} ;')
    for g in e.get('gender', []):
        t.append(f'  lexinfo:gender lexinfo:{g} ;')
    for f in e['forms']:
        if f['syr'] == e['lemma']:
            continue
        if f.get('root'):
            t.append(f'  gis:root {lit(f["syr"], "syc")} ;')
            continue
        pr = [f'a ontolex:Form', f'ontolex:writtenRep {lit(f["syr"], "syc")}']
        lab = f.get('label', '')
        if lab == 'pro':
            pr.append('gis:standsFor true')
        elif lab:
            pr.append(f'gis:label {lit(lab)}')
            for w in lab.split():
                if w in NUM:
                    pr.append(f'lexinfo:number lexinfo:{NUM[w]}')
                if w in GEN:
                    pr.append(f'lexinfo:gender lexinfo:{GEN[w]}')
            if lab in ('st. c.',):
                pr.append('lexinfo:case lexinfo:constructState')
        if f.get('doubt'):
            pr.append('gis:doubtfulReading true')
        t.append('  ontolex:otherForm [ ' + ' ; '.join(pr) + ' ] ;')
    for s in e['senses']:
        S = f'<{BASE}/e/{k}/s{s["n"]}>'
        t.append(f'  ontolex:sense {S} ;')
    for x in e['xrefs']:
        c = re.sub(r'[^ܐ-ܯ ]', '', x).strip()
        if c in known:
            t.append(f'  rdfs:seeAlso <{BASE}/e/{known[c]}> ;')
        else:
            t.append(f'  gis:xref {lit(x, "syc")} ;')
    for fr in e.get('scan', []):
        t.append(f'  gis:scan {scan_iri(fr)} ;')
    if e.get('doubt'):
        t.append('  gis:doubtfulReading true ;')
    t[-1] = t[-1].rstrip(' ;') + ' .'
    out = '\n'.join(t) + '\n'
    for s in e['senses']:
        S = f'<{BASE}/e/{k}/s{s["n"]}>'
        u = [f'{S} a ontolex:LexicalSense ;']
        if s['def']:
            u.append(f'  skos:definition {lit(s["def"], "la")} ;')
        if s['stem']:
            u.append(f'  gis:stem {lit(s["stem"])} ;')
        if s['form']:
            u.append(f'  gis:stemForm {lit(s["form"], "syc")} ;')
        for x in s['ex']:
            u.append(f'  lexicog:usageExample [ rdf:value {lit(x["syr"], "syc")} ; gis:translation {lit(x["la"], "la")} ] ;')
        u[-1] = u[-1].rstrip(' ;') + ' .'
        out += '\n'.join(u) + '\n'
    return out


def main(argv):
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(ROOT, 'data', 'lod', 'gis.ttl')
    S = json.load(open(os.path.join(ROOT, 'data', 'gis-struct.json'), encoding='utf-8'))
    K = keys(S)
    known = {}
    for e, k in zip(S, K):
        known.setdefault(re.sub(r'^\d+\.', '', e['hw']), k)
    pages = sorted({e['page'][0] for e in S})
    head = [f'<{BASE}> a lime:Lexicon ;', '  lime:language "syc" ;',
            '  dct:language <http://lexvo.org/id/iso639-3/syc> , <http://lexvo.org/id/iso639-3/lat> ;',
            '  dct:title "Linguae syriacae grammatica et chrestomathia cum glossario: Glossarium"@la ;',
            '  dct:creator "Henricus Gismondi S. J." ;', '  dct:publisher "Beryti, 1900 (editio altera)" ;',
            '  dct:source "OCR LexEikôn" ;', '  dct:rights "public domain" ;', f'  lime:lexicalEntries {len(S)} ;']
    head += [f'  lime:entry <{BASE}/e/{k}> ;' for k in K]
    head[-1] = head[-1].rstrip(' ;') + ' .'
    txt = PFX + '\n'.join(head) + '\n\n' + '\n'.join(entry_ttl(e, k, known) for e, k in zip(S, K))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(txt)
    print(f'{len(S)} entries -> {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main(sys.argv[1:])
