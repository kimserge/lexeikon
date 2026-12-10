#!/usr/bin/env python3
"""Durand – Cheikho 1897 (b-che): export data/che-struct.json (built by tools/che/build.py)
to RDF Turtle, following OntoLex-Lemon as tools/kun/rdf.py, tools/tch/rdf.py and tools/psm/rdf.py
(core + lexinfo + lime + lexicog + decomp).

usage: python3 tools/che/rdf.py [--out data/lod/che.ttl]

Model
  lime:Lexicon <…/che>                        lime:language "ar"; Latin glosses of the book, English of LexEikôn
  ontolex:LexicalEntry <…/che/e/{key}>        key = headword of LexEikôn (root, unvocalized; homonyms -2 …);
                                              canonicalForm = the vocalized first word of the card (@ar),
                                              che:header = the headword; verbs: lexinfo:partOfSpeech verb,
                                              che:imperfectVowel (a / i / o of the book)
  ontolex:LexicalSense <…/s0>                 basic stem (or the noun itself); skos:definition @la and @en
  ontolex:LexicalSense <…/s-II> … <…/s-X>     derived verbal stems II–X: che:stem, che:stemForm @ar
  ontolex:otherForm <…/f{i}>                  every Arabic word of the card that is not a phrase:
                                              masdars and imperative of the verb, derived words of the root
                                              (تَوْحِيد, وَاحِد …), their plurals, feminines, comparatives,
                                              nomina unitatis; che:label (label of the book: pl., f., comp. …,
                                              «masdar», «et» = co-ordinated word, «var» = variant),
                                              lexinfo:number / gender / degree / verbFormMood,
                                              che:formOf (the word whose plural etc. it is), che:variantOf, che:usageNote (qualifier of a variant in parentheses: in poesi, per licent., vulg.),
                                              che:gloss @la/@en, che:inSense (the verbal stem it derives from)
  ontolex:MultiwordExpression <…/mwe{j}>      phrases (هِمَّة عَلْيَاء) and examples of the book: decomp:subterm the
                                              entry, own sense with skos:definition @la/@en;
                                              lexicog:usageExample of the sense / che:usageExample of the form
  ety:etymology                               lemonEty, as in Tchubinov: جَهَنَّم ex heb. גי בני הנם -> EtyLink
                                              (etyLinkType borrowing / cognate for «cfr.») -> Etymon @he/@syc/@grc/@la
  che:reference                               Ch. 220, 3 / Gr. 157, 8° (Chrestomathy and Grammar of the volume), on the entry
                                              and on the form / phrase / sense it follows (جَهْدَهُمْ, Ch. 246, 14)
  rdfs:seeAlso                                v. وحد -> <…/che/e/وحد>
  che:scan                                    <…/data/che-scan/cNNN.webp#xywh=x,y,w,h> (pixels of the 1200-px webp)
"""
import json, re, sys, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SITE = 'https://kimserge.github.io/lexeikon'
LOD = SITE + '/lod'
BASE = LOD + '/che'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .
@prefix decomp: <http://www.w3.org/ns/lemon/decomp#> .
@prefix ety: <http://lari-datasets.ilc.cnr.it/lemonEty#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix che: <""" + BASE + """/vocab#> .

"""
FORM = {'pl.': [('number', 'plural')], 'it. pl.': [('number', 'plural')], 'comp. pl.': [('number', 'plural'), ('degree', 'comparative')],
        'fem. pl.': [('number', 'plural'), ('gender', 'feminine')], 'pl. f.': [('number', 'plural'), ('gender', 'feminine')],
        'f. pl.': [('number', 'plural'), ('gender', 'feminine')], 'f.': [('gender', 'feminine')], 'fem.': [('gender', 'feminine')],
        'dual.': [('number', 'dual')], 'comp.': [('degree', 'comparative')], 'imp.': [('verbFormMood', 'imperative')],
        'pass.': [('voice', 'passiveVoice')]}


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    return f'"{s}"' + (f'@{lang}' if lang else '')


def key(e):
    k = e['hw'] + (f'-{e["n"]}' if e.get('n', 1) > 1 else '')
    return k.replace(' ', '_').replace('/', '_')


def iri(*parts):
    return '<' + BASE + '/e/' + '/'.join(parts) + '>'


def close(lines):
    lines[-1] = lines[-1].rstrip(' ;') + ' .'
    return '\n'.join(lines) + '\n'


def scan_iri(s):
    pg, _, box = s.partition(':')
    x1, y1, x2, y2 = [int(v) * 1.2 for v in box.split(',')]   # thousandths of the width -> px of the 1200-px webp
    return f'<{SITE}/data/che-scan/{pg}.webp#xywh={round(x1)},{round(y1)},{round(x2 - x1)},{round(y2 - y1)}>'


def etym_ttl(target, ets):
    """lemonEty, as in tools/tch/rdf.py: جَهَنَّم ex heb. גי בני הנם -> Etymology / EtyLink (borrowing) / Etymon @he"""
    out = []
    for et in ets:
        links = []
        for x in et['sources']:
            src = f'[ a ety:Etymon ; rdfs:label {lit(x["form"], x["lang"] or None)}' + \
                  (' ; che:isRoot true' if x.get('root') else '') + \
                  (f' ; skos:definition {lit(et["gloss"], "la")}' if et['gloss'] and x is et['sources'][-1] else '') + ' ]'
            links.append(f'ety:hasEtyLink [ a ety:EtyLink ; ' +
                         (f'ety:etyLinkType {lit(et["type"])} ; ' if et['type'] else '') +
                         f'ety:etyTarget {target} ; ety:etySource {src} ]')
        lang = f' ; che:etymonLanguage {lit(et["lang"])}' if et['lang'] and not et['sources'] else ''
        out.append(f'  ety:etymology [ a ety:Etymology ; ' + ' ; '.join(links + [f'rdfs:comment {lit(et["raw"], "la")}']) + lang + ' ] ;')
    return out


def defs(d):
    out = []
    if d.get('la'):
        out.append(lit(d['la'], 'la'))
    if d.get('en'):
        out.append(lit(d['en'], 'en'))
    return out


def pages(p):
    p = sorted(set(p))
    return ', '.join(str(x) for x in p)


def entry_ttl(e, index):
    k = key(e)
    E = iri(k)
    t = [f'{E} a ontolex:LexicalEntry ;',
         f'  rdfs:label {lit(e["lemma"], "ar")} ;',
         f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(e["lemma"], "ar")} ] ;',
         f'  che:header {lit(e["hw"], "ar")} ;',
         f'  dct:bibliographicCitation {lit("Durand – Cheikho 1897, p. " + pages(e["page"]))} ;']
    if e.get('n'):
        t.append(f'  lexinfo:homonymNumber {e["n"]} ;')
    if e['pos']:
        t.append(f'  lexinfo:partOfSpeech lexinfo:{e["pos"]} ;')
    for v in e.get('conj', []):
        t.append(f'  che:imperfectVowel {lit(v)} ;')
    for r in e['refs']:
        t.append(f'  che:reference {lit(r)} ;')
    for x in e['xrefs']:
        T = index.get(x)
        t.append(f'  rdfs:seeAlso {T} ;' if T else f'  che:seeRoot {lit(x, "ar")} ;')
    t += etym_ttl(E, e.get('etym', []))
    for s in e['scan']:
        t.append(f'  che:scan {scan_iri(s)} ;')
    body = []
    sid = {}
    for s in e['senses']:
        S = iri(k, s['id'])
        sid[s['id']] = S
        t.append(f'  ontolex:sense {S} ;')
        st = [f'{S} a ontolex:LexicalSense ;']
        d = {l: '; '.join(s['def'][l]) for l in ('la', 'en') if s['def'].get(l)}
        if defs(d):
            st.append(f'  skos:definition {" , ".join(defs(d))} ;')
        if s['stem']:
            st.append(f'  che:stem {lit(s["stem"])} ;')
            if s['stemForm']:
                st.append(f'  che:stemForm {lit(s["stemForm"], "ar")} ;')
        for r in s.get('refs', []):
            st.append(f'  che:reference {lit(r)} ;')
        s['_ttl'] = st
    F = [iri(k, f'f{i}') for i in range(1, len(e['forms']) + 1)]
    fx = {i: [] for i in range(len(F))}
    for i, f in enumerate(e['forms']):
        t.append(f'  ontolex:otherForm {F[i]} ;')
        ft = [f'{F[i]} a ontolex:Form ;', f'  ontolex:writtenRep {lit(f["ar"], "ar")} ;']
        if f['label']:
            ft.append(f'  che:label {lit(f["label"])} ;')
            for p, v in FORM.get(f['label'], []):
                ft.append(f'  lexinfo:{p} lexinfo:{v} ;')
        if 'of' in f:
            rel = 'che:variantOf' if f['label'] == 'var' else 'che:formOf'
            ft.append(f'  {rel} {F[f["of"] - 1] if f["of"] else E} ;')
        if f.get('note'):   # مَلِك (in poesi مَلْك): qualifier of a variant given in parentheses
            ft.append(f'  che:usageNote {lit(f["note"], "la")} ;')
        if defs(f['gloss']):
            ft.append(f'  che:gloss {" , ".join(defs(f["gloss"]))} ;')
        for r in f.get('refs', []):
            ft.append(f'  che:reference {lit(r)} ;')
        ft += etym_ttl(F[i], f.get('etym', []))
        if f.get('sense') and f['sense'] in sid:
            ft.append(f'  che:inSense {sid[f["sense"]]} ;')
        fx[i] = ft
    for j, p in enumerate(e['phrases'], 1):
        M, MS = iri(k, f'mwe{j}'), iri(k, f'mwe{j}', 's1')
        one = ' ' not in p['ar']
        mt = [f'{M} a {"ontolex:LexicalEntry" if one else "ontolex:MultiwordExpression"} ;',
              f'  rdfs:label {lit(p["ar"], "ar")} ;',
              f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(p["ar"], "ar")} ] ;',
              f'  {"che:derivedFrom" if one else "decomp:subterm"} {E} ;']
        if p.get('example'):
            mt.append('  che:exampleOfTheBook true ;')
        for r in p.get('refs', []):
            mt.append(f'  che:reference {lit(r)} ;')
        if defs(p['gloss']):
            mt += [f'  ontolex:sense {MS} .', f'{MS} a ontolex:LexicalSense ;',
                   f'  skos:definition {" , ".join(defs(p["gloss"]))} .']
        body.append(close(mt) if not defs(p['gloss']) else '\n'.join(mt) + '\n')
        ex = f'[ rdf:value {lit(p["ar"], "ar")} ; che:phrase {M} ]'
        if p.get('form') and p['form'] - 1 in fx:
            fx[p['form'] - 1].append(f'  che:usageExample {ex} ;')
        else:
            sx = next((s for s in e['senses'] if s['id'] == p.get('sense')), None) or (e['senses'] or [None])[0]
            if sx:
                sx['_ttl'].append(f'  lexicog:usageExample {ex} ;')
            else:
                t.append(f'  che:usageExample {ex} ;')
    for s in e['senses']:
        body.append(close(s.pop('_ttl')))
    for i in range(len(F)):
        body.append(close(fx[i]))
    return close(t) + ''.join(body)


def main(argv):
    out = os.path.join(ROOT, 'data', 'lod', 'che.ttl')
    if '--out' in argv:
        out = argv[argv.index('--out') + 1]
    S = json.load(open(os.path.join(ROOT, 'data', 'che-struct.json'), encoding='utf-8'))
    index = {}
    for e in S:
        index.setdefault(e['hw'], iri(key(e)))
    head = [f'<{BASE}> a lime:Lexicon ;',
            '  lime:language "ar" ;',
            '  dct:language <http://lexvo.org/id/iso639-3/ara> , <http://lexvo.org/id/iso639-3/lat> , '
            '<http://lexvo.org/id/iso639-3/eng> ;',
            '  dct:title "Elementa grammaticae Arabicae cum chrestomathia, lexico variisque notis: Lexicon"@la ;',
            '  dct:creator "Alphonse Durand" , "Louis Cheikho" ;',
            '  dct:publisher "Beryti: Typographia PP. Soc. Jesu, 1897" ;',
            '  dct:source "LexEikôn (Latin text of the book; English translation by LexEikôn)" ;',
            '  dct:rights "public domain (book); English translation: LexEikôn" ;',
            f'  lime:lexicalEntries {len(S)} ;']
    head += [f'  lime:entry {iri(key(e))} ;' for e in S]
    txt = PFX + close(head) + '\n' + '\n'.join(entry_ttl(e, index) for e in S)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(txt)
    print(f'{len(S)} entries -> {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main(sys.argv[1:])
