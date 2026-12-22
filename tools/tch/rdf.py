#!/usr/bin/env python3
"""Tchoubinof 1840 (b-tch): export data/tch-struct.json (built by tools/tch/build.py)
to RDF Turtle, following OntoLex-Lemon as in tools/kun/rdf.py
(core + lexinfo + vartrans + lime + FrAC + decomp; etymology: lemonEty).

usage: python3 tools/tch/rdf.py [--out data/lod/tch.ttl]

Model
  lime:Lexicon <…/tch>                         one per dictionary, lime:language "ka"
  ontolex:LexicalEntry <…/tch/e/{key}>         headword (@ka), header, page, pos (lexinfo)
    ontolex:otherForm <…/f{i}>                 header variants (აბბა / ამბა), plural (lexinfo:number),
                                               verb forms of the header or of a sense (tch:label «v. act.»),
                                               derived participles «p. p.» (lexinfo:verbFormMood participle,
                                               voice passive) with tch:gloss @ru/@fr, tch:inSense
  ontolex:LexicalSense <…/s{n}>                skos:definition @ru and @fr (Chubinov's numbered senses
                                               by LexEikôn; an entry without numbers has one sense s0);
                                               lexinfo pos of the sense goes into tch:posLabel
  ontolex:MultiwordExpression <…/mwe{j}>       phrases (სახალხო აბანო), decomp:subterm the entry,
                                               own sense with skos:definition @ru/@fr;
                                               also lexicog:usageExample of the source sense
  frac:Attestation                             loci (Marc. XIV, 36 -> frac:locus "Mk 14,36")
  lemonEty:Etymology                           (pers. ابزن) -> Etymon @fa via EtyLink
  tch:scan                                     scan fragment(s): <…/data/tch-scan/tNNNN.webp#xywh=x,y,w,h>
  rdfs:seeAlso                                 corresponding entries of b-kac and b-agwb
                                               (<…/lod/kac/e/…>, <…/lod/agwb/e/…>; reserved IRIs)
"""
import json, re, sys, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
LOD = 'https://kimserge.github.io/lexeikon/lod'
BASE = LOD + '/tch'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix vartrans: <http://www.w3.org/ns/lemon/vartrans#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix frac: <http://www.w3.org/ns/lemon/frac#> .
@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .
@prefix decomp: <http://www.w3.org/ns/lemon/decomp#> .
@prefix ety: <http://lari-datasets.ilc.cnr.it/lemonEty#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix tch: <""" + BASE + """/vocab#> .

"""
POS = {'n. s.': 'noun', 'n. act.': 'noun', 'adj.': 'adjective', 'v. a.': 'verb', 'v. act.': 'verb',
       'v. n.': 'verb', 'v. r.': 'verb', 'interj.': 'interjection', 'interj. pop.': 'interjection',
       'adv.': 'adverb', 'pron.': 'pronoun', 'conj.': 'conjunction', 'praep.': 'preposition',
       'v. tr.': 'verb', 'n. s. act.': 'noun', 'inter': 'interjection', 'inter.': 'interjection', 'int.': 'interjection', 'prép.': 'preposition', 'conj.': 'conjunction', 'v.': 'verb', 'n. a.': 'verb', 'p.': 'verb', 'r.': 'verb', 'n.': 'verb', 'part. nég.': 'particle', 'part.': 'particle', 'adj. num.': 'numeral', 'adj. poss.': 'adjective', 'v. imp.': 'verb', 'v. trans.': 'verb', 'v. p.': 'verb', 'prép. insép.': 'preposition'}
# v. a./v. act. = transitive, v. n. = intransitive, v. r. = reflexive (kept as tch:posLabel)
BOOKS = {'Marc.': 'Mk', 'Matth.': 'Mt', 'Luc.': 'Lk', 'Joan.': 'Jh', 'Ps.': 'Ps'}
KA = re.compile(r'[\u10a0-\u10ff\u0302]+(?:-[\u10a0-\u10ff\u0302]+)*')   # \u0302: უ̂ of the book


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    return f'"{s}"' + (f'@{lang}' if lang else '')


def key(hw):
    m = re.match(r'^(\d+)\.(.*)$', hw)
    k = (m.group(2) + '-' + m.group(1)) if m else hw
    return k.replace(' ', '_').replace('/', '_')


def iri(*parts, base=BASE):
    return '<' + base + '/e/' + '/'.join(parts) + '>'


def roman(r):
    v, M = 0, {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100}
    for i, c in enumerate(r):
        n = M[c]
        v += -n if i + 1 < len(r) and M[r[i + 1]] > n else n
    return v


def locus(l):
    m = re.match(r'^(\w+\.)\s*([IVXLC]+),\s*(\d+)$', l)
    if m and m.group(1) in BOOKS:
        return f'{BOOKS[m.group(1)]} {roman(m.group(2))},{m.group(3)}'
    return None


def close(lines):
    lines[-1] = lines[-1].rstrip(' ;') + ' .'
    return '\n'.join(lines) + '\n'


def att(l):
    n = locus(l)
    a = f'[ a frac:Attestation ; frac:locus {lit(n or l)}'
    if n:
        a += f' ; tch:locusAsPrinted {lit(l)}'
    return a + ' ]'


def entry_ttl(e):
    k = key(e['hw'])
    E = iri(k)
    t = [f'{E} a ontolex:LexicalEntry ;',
         f'  rdfs:label {lit(e["lemma"], "ka")} ;',
         f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(e["lemma"], "ka")} ] ;',
         f'  tch:header {lit(e["header"])} ;']
    a, b = e['page']
    t.append(f'  dct:bibliographicCitation {lit("Tchoubinof 1840, p. " + (str(a) if a == b else f"{a}–{b}"))} ;')
    m = re.match(r'^(\d+)\.', e['hw'])
    if m:
        t.append(f'  tch:homonymNumber {m.group(1)} ;')
    pos = set(POS[p] for p in e.get('pos', []))
    for s in e['senses']:
        pos |= set(POS[p] for p in s['pos'])
    for p in sorted(pos):
        t.append(f'  lexinfo:partOfSpeech lexinfo:{p} ;')
    for p in e.get('pos', []):
        t.append(f'  tch:posLabel {lit(p)} ;')
    body = []
    fi = 0

    def form(rep, extra, sense=None):
        nonlocal fi
        fi += 1
        F = iri(k, f'f{fi}')
        t.append(f'  ontolex:otherForm {F} ;')
        ft = [f'{F} a ontolex:Form ;', f'  ontolex:writtenRep {lit(rep, "ka")} ;'] + extra
        if sense:
            ft.append(f'  tch:inSense {sense} ;')
        body.append(close(ft))

    for v in e.get('variants', []):
        form(v, ['  tch:label "variant" ;'])
    for v in e.get('plural', []):
        form(v, ['  lexinfo:number lexinfo:plural ;'])
    for v in e.get('forms', []):
        form(v['ka'], [f'  tch:label {lit(" ".join(e.get("pos", [])) or "form")} ;']
             + ([f'  tch:abbreviatedAs {lit(v["abbr"], "ka")} ;'] if v.get('abbr') else []))
    if e.get('forms_raw'):
        t.append(f'  tch:formsAsPrinted {lit(e["forms_raw"], "ka")} ;')
    for ety_i, et in enumerate(e.get('etym', []), 1):
        lab = re.sub(r'[\u0591-\u05c7]', '', et['form'])
        t.append(f'  ety:etymology [ a ety:Etymology ; ety:hasEtyLink [ a ety:EtyLink ; '
                 f'ety:etyTarget {E} ; ety:etySource [ a ety:Etymon ; rdfs:label {lit(lab, et["lang"])} ; '
                 f'tch:langLabel {lit(et["abbr"])} ] ] ] ;')
    for sg in e.get('scan', []):   # scan fragment as a W3C media fragment (pixels of the 1200-px webp)
        pg, r = sg.split(':'); x0, y0, x1, y1 = [int(v) * 1.2 for v in r.split(',')]
        t.append(f'  tch:scan <https://kimserge.github.io/lexeikon/data/tch-scan/{pg}.webp'
                 f'#xywh={round(x0)},{round(y0)},{round(x1 - x0)},{round(y1 - y0)}> ;')
    for kd in ('kac',):   # no links to AGWB (removed from the site, 22.12.2026)
        for h in e.get('check', {}).get(kd, []):
            t.append(f'  rdfs:seeAlso {iri(key(h), base=LOD + "/" + kd)} ;')
    for x in e.get('xrefs', []):
        t.append(f'  rdfs:seeAlso {iri(key(x))} ;')
    mwe = 0
    for s in e['senses']:
        S = iri(k, 's' + s['n'])
        t.append(f'  ontolex:sense {S} ;')
        st = [f'{S} a ontolex:LexicalSense ;', f'  tch:senseNumber {lit(s["n"])} ;']
        if s['def'].get('ru'):
            st.append(f'  skos:definition {lit(s["def"]["ru"], "ru")} , {lit(s["def"]["fr"], "fr")} ;')
        for p in s['pos']:
            st.append(f'  tch:posLabel {lit(p)} ;')
        for l in s['loci']:
            st.append(f'  frac:attestation {att(l)} ;')
        if s.get('forms_raw'):
            st.append(f'  tch:formsAsPrinted {lit(s["forms_raw"], "ka")} ;')
        for v in s['forms']:
            form(v['ka'], [f'  tch:label {lit(" ".join(s["pos"]) or "form")} ;']
                 + ([f'  tch:abbreviatedAs {lit(v["abbr"], "ka")} ;'] if v.get('abbr') else []), S)
        for d in s['der']:
            ex = [f'  tch:label {lit(d["label"])} ;',
                  f'  tch:gloss {lit(d["ru"], "ru")} , {lit(d["fr"], "fr")} ;']
            if d['label'] == 'p. p.':
                ex += ['  lexinfo:verbFormMood lexinfo:participle ;', '  lexinfo:voice lexinfo:passiveVoice ;',
                       '  lexinfo:tense lexinfo:past ;']
            form(d['ka'], ex, S)
        comp = []
        for x in s['ex']:
            if '{' in x['ka']:   # usage example «A вм. B»: contracted form A = full form B
                a_, b_ = [y.strip() for y in re.split(r'_?\{[^{}]*\}_?', x['ka'], maxsplit=1)]
                st.append(f'  lexicog:usageExample [ rdf:value {lit(a_, "ka")} ; tch:insteadOf {lit(b_, "ka")} ; '
                          f'skos:definition {lit(x["ru"], "ru")} , {lit(x["fr"], "fr")} ] ;')
                continue
            mwe += 1
            M = iri(k, f'mwe{mwe}')
            MS = iri(k, f'mwe{mwe}', 's1')
            mt = [f'{M} a ontolex:MultiwordExpression ;' if ' ' in x['ka'] else f'{M} a ontolex:LexicalEntry ;',
                  f'  rdfs:label {lit(x["ka"], "ka")} ;',
                  f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(x["ka"], "ka")} ] ;',
                  f'  decomp:subterm {E} ;' if ' ' in x['ka'] else f'  tch:derivedFrom {E} ;',
                  f'  ontolex:sense {MS} .',
                  f'{MS} a ontolex:LexicalSense ;',
                  f'  skos:definition {lit(x["ru"], "ru")} , {lit(x["fr"], "fr")} .']
            body.append('\n'.join(mt) + '\n')
            st.append(f'  lexicog:usageExample [ rdf:value {lit(x["ka"], "ka")} ; tch:phrase {M} ] ;')
        body.append(close(st))
    return close(t) + ''.join(body)


def main(argv):
    out = os.path.join(ROOT, 'data', 'lod', 'tch.ttl')
    if '--out' in argv:
        out = argv[argv.index('--out') + 1]
    S = json.load(open(os.path.join(ROOT, 'data', 'tch-struct.json'), encoding='utf-8'))
    head = [f'<{BASE}> a lime:Lexicon ;',
            '  lime:language "ka" ;',
            '  dct:language <http://lexvo.org/id/iso639-3/kat> , <http://lexvo.org/id/iso639-3/rus> , '
            '<http://lexvo.org/id/iso639-3/fra> ;',
            '  dct:title "Грузинско-русско-французскій словарь / Dictionnaire géorgien-russe-français"@fr ;',
            '  dct:creator "Давид Чубинов (Dawith Tchoubinof)" ;',
            '  dct:publisher "Санктпетербургъ: Императорская Академія Наукъ, 1840" ;',
            '  dct:source "OCR LexEikôn (scan: Google Books)" ;',
            '  dct:rights "public domain" ;',
            f'  lime:lexicalEntries {len(S)} ;']
    head += [f'  lime:entry {iri(key(e["hw"]))} ;' for e in S]
    txt = PFX + close(head) + '\n' + '\n'.join(entry_ttl(e) for e in S)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(txt)
    print(f'{len(S)} entries -> {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main(sys.argv[1:])
