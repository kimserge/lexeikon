#!/usr/bin/env python3
"""Jastrow (b-jas): export data/jas-struct.json (built by tools/jas/build.py) to RDF Turtle,
following OntoLex-Lemon as for Tchoubinof (tools/tch/rdf.py), Künzle and Gismondi (tools/gis/rdf.py).

usage: python3 tools/jas/rdf.py   -> data/lod/jas-1.ttl (lexicon, א–ל), data/lod/jas-2.ttl (מ–ת)
(two files, each under GitHub's 50 MB limit; together one graph)

Model
  lime:Lexicon <…/jas>                       lime:language "arc" (the dictionary is treated as Aramaic); definitions in English
  ontolex:LexicalEntry <…/jas/e/{key}>       rdfs:label = headword (vowels of the book) @arc; dct:language "arc";
                                             Jastrow's own label «ch.» / «h. a. ch.» kept as jas:jastrowLanguageLabel;
                                             jas:header (head line as printed), jas:homonymNumber
    ontolex:canonicalForm                    the headword
    ontolex:otherForm                        other headwords of the head line
    jas:root                                 √ of the head line
    lexinfo:partOfSpeech / gender            from m., f., adj., pr. n. …
  ontolex:LexicalSense <…/s{n}>              one gloss of the book: skos:definition @en (the translation only);
                                             jas:senseNumber; jas:formNote (pl. …, phrase); rdfs:comment (the rest);
                                             verbal stems (Pi., Hif., Pa., Af., Ithpa. …): jas:stem, jas:stemForm
    lexicog:usageExample                     quotation: rdf:value @arc/@he, jas:translation @en, jas:place, dct:source
    jas:attestation                          <https://www.sefaria.org/…> passages cited without quotation
    jas:textualNote                          [ rdf:value (variant readings, Ar., Ms., ed. …) ; dct:source <…> ]
  rdfs:seeAlso / jas:xref                    cross references of the book (↗)
  dct:source                                 <https://www.sefaria.org/Jastrow,_…> (the digitization used)
"""
import json, re, sys, os, collections, urllib.parse

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/jas'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix jas: <""" + BASE + """/vocab#> .

"""
SUP = '¹²³⁴⁵⁶⁷⁸⁹'


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    return f'"{s}"' + (f'@{lang}' if lang else '')


def iri_part(s):
    """IRI segment: Unicode kept as is (Turtle IRIs), only characters illegal in an IRIREF escaped"""
    return ''.join(c if (ord(c) > 127 or c.isalnum() or c in '_-.~()*׳') and c not in '<>"{}|^`\\%' else
                   urllib.parse.quote(c) for c in s.replace(' ', '_'))


def sefaria(ref):
    """'Berakhot 18b:14' -> https://www.sefaria.org/Berakhot.18b.14"""
    m = re.match(r'^(.*?)\s+(\d[\w:\-]*)$', ref)
    if m:
        p = m.group(1).replace(' ', '_') + '.' + m.group(2).replace(':', '.')
    else:
        p = ref.replace(' ', '_')
    return '<https://www.sefaria.org/' + iri_part(p) + '>'


def keys(S):
    out = []
    for e in S:
        m = re.match(r'^(\d+)\.(.*)$', e['hw'])
        k = (m.group(2) + '-' + m.group(1)) if m else e['hw']
        out.append(iri_part(k))
    return out


def main(argv):
    outs = [os.path.join(ROOT, 'data', 'lod', f'jas-{i}.ttl') for i in (1, 2)]
    S = json.load(open(os.path.join(ROOT, 'data', 'jas-struct.json'), encoding='utf-8'))
    K = keys(S)
    strip = lambda w: re.sub(r'[\u0591-\u05C7]', '', w)
    known = collections.defaultdict(list)
    for e, k in zip(S, K):
        known[strip(re.sub(r'^\d+\.', '', e['hw']))].append(k)

    def xr(t, x):
        hm = re.search('[' + SUP + ']$', x)
        n = SUP.index(hm.group(0)) if hm else 0
        c = strip(x.rstrip(SUP))
        if c in known and n < len(known[c]):
            t.append(f'  rdfs:seeAlso <{BASE}/e/{known[c][n]}> ;')
        else:
            t.append(f'  jas:xref {lit(x, "arc")} ;')

    W = [open(o, 'w', encoding='utf-8') for o in outs]
    for w in W:
        w.write(PFX)
    W[0].write(f'<{BASE}> a lime:Lexicon ;\n  lime:language "arc" ;\n'
            '  dct:title "Jastrow, A Dictionary of the Targumim, the Talmud Babli and Yerushalmi, and the Midrashic Literature"@en ;\n'
            '  dct:creator "Marcus Jastrow" ;\n  dct:publisher "London: Luzac / New York: Putnam, 1903" ;\n'
            '  dct:source <https://www.sefaria.org/Jastrow> ;\n'
            '  dct:rights "Public domain (1903); digitization Sefaria.org (London, Luzac, 1903; digitized by Sefaria), no use restrictions" ;\n'
            f'  lime:lexicalEntries {len(S)} .\n\n')
    nsrc = 0
    for e, k in zip(S, K):
        E = f'<{BASE}/e/{k}>'
        lg = 'arc'
        w = W[0] if strip(e['lemma']).lstrip('*')[:1] <= 'ל' else W[1]
        t = [f'{E} a ontolex:LexicalEntry ;',
             f'  lime:entry <{BASE}> ;' if False else f'  rdfs:isDefinedBy <{BASE}> ;',
             f'  rdfs:label {lit(e["lemma"], lg)} ;',
             '  dct:language "arc" ;',
             f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(e["lemma"], lg)} ] ;']
        if e.get('jastrowLang'):
            t.append(f'  jas:jastrowLanguageLabel {lit(e["jastrowLang"])} ;')
        if e['header']:
            t.append(f'  jas:header {lit(e["header"])} ;')
        if e.get('n'):
            t.append(f'  jas:homonymNumber {e["n"]} ;')
        for p in dict.fromkeys(e['pos']):
            t.append(f'  lexinfo:partOfSpeech lexinfo:{p} ;')
        for g in dict.fromkeys(e['gender']):
            t.append(f'  lexinfo:gender lexinfo:{g} ;')
        for a in e['alt']:
            t.append(f'  ontolex:otherForm [ a ontolex:Form ; ontolex:writtenRep {lit(a, lg)} ] ;')
        if e['root']:
            t.append(f'  jas:root {lit(e["root"], lg)} ;')
        SS = []
        for sec in e['sections']:
            for sn in sec['senses']:
                for b, B in enumerate(sn['blocks']):
                    SS.append((sec, sn, b, B))
                if not sn['blocks'] and sn['tc']:
                    SS.append((sec, sn, 0, {'prefix': '', 'gloss': '', 'note': '', 'ex': [], 'places': [], 'see': [], 'xrefs': []}))
        for i in range(len(SS)):
            t.append(f'  ontolex:sense <{BASE}/e/{k}/s{i + 1}> ;')
        for x in dict.fromkeys(e['xrefs']):
            xr(t, x)
        t.append(f'  dct:source {sefaria(e["sefaria"])} ;')
        t[-1] = t[-1].rstrip(' ;') + ' .'
        w.write('\n'.join(t) + '\n')
        for i, (sec, sn, b, B) in enumerate(SS):
            S_ = f'<{BASE}/e/{k}/s{i + 1}>'
            u = [f'{S_} a ontolex:LexicalSense ;']
            if sn['n'] and b == 0:
                u.append(f'  jas:senseNumber {lit(sn["n"])} ;')
            if B['gloss']:
                u.append(f'  skos:definition {lit(B["gloss"], "en")} ;')
            if B['prefix']:
                u.append(f'  jas:formNote {lit(B["prefix"])} ;')
            if B['note']:
                u.append(f'  rdfs:comment {lit(B["note"])} ;')
            if sec['stem']:
                u.append(f'  jas:stem {lit(sec["stem"])} ;')
            if sec['form']:
                u.append(f'  jas:stemForm {lit(sec["form"], lg)} ;')
            for x in B['ex']:
                pr = [f'rdf:value {lit(x["q"], lg)}']
                if x['tr']:
                    pr.append(f'jas:translation {lit(x["tr"], "en")}')
                if x['place']:
                    pr.append(f'jas:place {lit(x["place"])}')
                if x['ref']:
                    pr.append(f'dct:source {sefaria(x["ref"])}')
                u.append('  lexicog:usageExample [ ' + ' ; '.join(pr) + ' ] ;'); nsrc += 1
            for p in B['places']:
                if p['ref']:
                    u.append(f'  jas:attestation {sefaria(p["ref"])} ;'); nsrc += 1
            for x in dict.fromkeys(B['xrefs']):
                if x not in e['xrefs']:
                    xr(u, x)
            if b == 0:
                for tn in sn['tc']:
                    pr = [f'rdf:value {lit(tn["text"])}'] + [f'dct:source {sefaria(r)}' for r in dict.fromkeys(tn['refs']) if r and not r.startswith('Jastrow')]
                    u.append('  jas:textualNote [ ' + ' ; '.join(pr) + ' ] ;')
            u[-1] = u[-1].rstrip(' ;') + ' .'
            w.write('\n'.join(u) + '\n')
    for w in W:
        w.close()
    print(f'{len(S)} entries, {nsrc} attestations -> ' + ', '.join(f'{os.path.basename(o)} ({os.path.getsize(o) // 1024 // 1024} MB)' for o in outs))


if __name__ == '__main__':
    main(sys.argv)
