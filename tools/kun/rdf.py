#!/usr/bin/env python3
"""Künzle (b-kun): export the structured model (tools/kun/kunstruct.py) to RDF Turtle,
following OntoLex-Lemon (core + lexinfo + vartrans + lime + FrAC).

usage: python3 tools/kun/rdf.py [--out data/lod/kun.ttl] [hw ...]

Model
  lime:Lexicon  <…/kun>                       one per dictionary
  ontolex:LexicalEntry <…/kun/e/{key}>        headword, header, page, notes
  ontolex:LexicalSense <…/kun/e/{key}/s{n}>   skos:definition @fr/@de (Künzle's numbered senses;
                                              an entry without numbered senses gets one sense s0)
  ontolex:Form <…/kun/e/{key}/f{i}>           one per grammatical label (3.sg.ind.aor.a …),
                                              lexinfo features, kun:label, kun:inSense
  frac:Attestation (blank node)               quotation @xcl, one frac:locus per verse,
                                              kun:variant "M: …" for manuscript readings
  vartrans:Translation (blank node)           Greek equivalents (@grc) of a sense
  rdfs:seeAlso                                ↗ cross references
  Free lines inside a sense are typed by kunstruct.classify():
    nuance       -> sub-sense <…/s{n}.{j}> (skos:broader the sense, skos:definition = Künzle's gloss),
                    listed as lexicog:subComponent of the sense's lexicog:LexicographicComponent;
                    examples as frac:Attestation (also lexicog:usageExample on the component)
    construction -> synsem:SyntacticFrame <…/frame{j}> (entry synsem:synBehavior), gloss, attestations;
                    an Armenian multi-word pattern is also an ontolex:MultiwordExpression <…/mwe{j}>
                    with decomp:subterm the entry
    translation  -> vartrans:Translation to the Greek lexical entry (@grc), gloss and attestations
    note         -> skos:note
  Frequencies '(30×)' -> frac:frequency [ a frac:CorpusFrequency ; rdf:value 30 ; frac:corpus <…/corpus/NT-Gospels> ];
  manuscript readings '(M: …)' -> frac:attestation [ frac:quotation … ; frac:observedIn <…/witness/M> ].
"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import kunstruct as S   # tools/kun/kunstruct.py

BASE = 'https://kimserge.github.io/lexeikon/lod/kun'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix vartrans: <http://www.w3.org/ns/lemon/vartrans#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix frac: <http://www.w3.org/ns/lemon/frac#> .
@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .
@prefix synsem: <http://www.w3.org/ns/lemon/synsem#> .
@prefix decomp: <http://www.w3.org/ns/lemon/decomp#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix kun: <""" + BASE + """/vocab#> .

"""
LEX = {'person': {'first': 'firstPerson', 'second': 'secondPerson', 'third': 'thirdPerson'},
       'number': {'singular': 'singular', 'plural': 'plural'},
       'mood': {'indicative': 'indicative', 'subjunctive': 'subjunctive', 'imperative': 'imperative',
                'exhortative': 'subjunctive'},
       'tense': {'present': 'present', 'aorist': 'past', 'imperfect': 'past'},
       'voice': {'active': 'activeVoice', 'mediopassive': 'middleVoice'},
       'case': {'nominative': 'nominativeCase', 'genitive': 'genitiveCase', 'dative': 'dativeCase',
                'accusative': 'accusativeCase', 'ablative': 'ablativeCase',
                'instrumental': 'instrumentalCase', 'locative': 'locativeCase', 'vocative': 'vocativeCase'},
       'verbForm': {'infinitive': 'infinitive', 'participle': 'participle'}}
ASPECT = {'aorist': 'perfective', 'imperfect': 'imperfective'}


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    return f'"{s}"' + (f'@{lang}' if lang else '')


def key(hw):
    m = re.match(r'^(\d+)\.(.*)$', hw)
    k = (m.group(2) + '-' + m.group(1)) if m else hw
    k = k.replace('[', '').replace(']', '').replace(' ', '_').replace('~', '').replace('/', '_')
    k = re.sub(r'^-', '_', k)
    return k


def iri(*parts):
    return '<' + BASE + '/e/' + '/'.join(parts) + '>'


def entry_ttl(e, keys):
    k = keys[e['id']]
    E = iri(k)
    out = []
    t = [f'{E} a ontolex:LexicalEntry ;',
         f'  rdfs:label {lit(e["hw"], "xcl")} ;',
         f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(re.sub(r"^\d+\.", "", e["hw"]), "xcl")} ] ;',
         f'  kun:header {lit(e["header"], "xcl")} ;']
    if e.get('nameType') in ('ON', 'PN'):
        t.append('  lexinfo:partOfSpeech lexinfo:properNoun ;')
    if e.get('nameType'):
        t.append(f'  kun:nameType {lit(e["nameType"])} ;')
    if e.get('page'):
        a, b = e['page']
        t.append(f'  dct:bibliographicCitation {lit("Künzle 1984, II, p. " + (str(a) if a == b else f"{a}–{b}"))} ;')
    for n in e.get('notes', []):
        t += note(n)
    for x in e.get('xrefs', []):
        if x['to'] in keys.values() or True:
            t.append(f'  rdfs:seeAlso {iri(key(x["to"]))} ;')
    senses = e.get('senses') or []
    general = {'n': '0', 'def': e.get('def'), 'greek': e.get('greek', []), 'forms': e.get('forms', []),
               'items': e.get('items', [])}
    if not senses or general['forms'] or general['greek'] or general['def'] or general['items']:
        senses = [general] + senses
    fi = 0
    body = []
    trans = []
    for s in senses:
        if s['n'] == '0' and not (s.get('def') or s.get('greek') or s.get('forms') or s.get('items')):
            continue
        sid = iri(k, 's' + s['n'])
        t.append(f'  ontolex:sense {sid} ;')
        st = [f'{sid} a ontolex:LexicalSense ;', f'  kun:senseNumber {lit(s["n"])} ;']
        d = s.get('def')
        if d:
            for x in S.xrefs_of(d.get('fr', '')):
                st.append(f'  rdfs:seeAlso {iri(key(x["to"]))} ;')
            d = {kk: re.sub(r'\s*\[↗[^\]]*\]', '', vv).strip() for kk, vv in d.items() if vv}
            if 'fr' in d and d.get('de') and d['de'] != d['fr']:
                st += [f'  skos:definition {lit(d["fr"], "fr")} , {lit(d["de"], "de")} ;']
            else:
                st += [f'  skos:definition {lit(d["fr"])} ;']
        for n in s.get('notes', []):
            st += note(n)
        if s.get('pattern'):
            it0 = {'type': 'construction', 'pattern': s['pattern'], 'raw': s['pattern']}
            if s.get('gloss'):
                it0['gloss'] = [s['gloss']]
            _, pb, _ = items_ttl(k, sid, s['n'] + 'p', [it0], E)
            body += pb
            t.extend(ibody_entry_links(pb))
        if s.get('items'):
            ist, ibody, itrans = items_ttl(k, sid, s['n'], s['items'], E)
            st += ist; body += ibody; trans += itrans
            if ibody:
                t.extend(x for x in ibody_entry_links(ibody))
        for g in s.get('greek', []):
            for item, cnt in greek_items(g['gr']):
                tr = (f'[ a vartrans:Translation ; vartrans:source {sid} ;\n  vartrans:target [ a ontolex:LexicalSense ; '
                      f'ontolex:isSenseOf [ a ontolex:LexicalEntry ; rdfs:label {lit(item, "grc")} ] ]')
                if cnt:
                    tr += f' ;\n  frac:frequency [ a frac:CorpusFrequency ; rdf:value {cnt} ; frac:corpus <{BASE}/corpus/NT-Gospels> ]'
                for l in g.get('loci', []):
                    tr += f' ;\n  frac:locus {lit(l)}'
                trans.append(tr + ' ] .\n')
        body.append(close(st))
        for f in s.get('forms', []):
            fi += 1
            fid = iri(k, f'f{fi}')
            t.append(f'  ontolex:otherForm {fid} ;')
            ft = [f'{fid} a ontolex:Form ;', f'  kun:label {lit(f["label"])} ;', f'  kun:inSense {sid} ;']
            words = [a['text'] for a in f['att'] if a['text'] and ' ' not in a['text'] and re.fullmatch(r'[\u0531-\u0587\u055a-\u055f\-՛]+', a['text'])]
            if words:
                w = max(set(words), key=words.count)
                ft.append(f'  ontolex:writtenRep {lit(w, "xcl")} ;')
            m = f['morph']
            for p, v in m.items():
                if p in LEX and v in LEX[p]:
                    ft.append(f'  lexinfo:{p} lexinfo:{LEX[p][v]} ;')
                if p == 'tense' and v in ASPECT:
                    ft.append(f'  lexinfo:aspect lexinfo:{ASPECT[v]} ;')
                if p == 'mood' and v == 'exhortative':
                    ft.append('  kun:mood "exhortative" ;')
                if p == 'variantOnly':
                    ft.append('  kun:variantForm true ;')
            for a in f['att']:
                at = '[ a frac:Attestation'
                if a.get('text'):
                    at += f' ; frac:quotation {lit(a["text"], "xcl")}'
                for l in a.get('loci', []):
                    at += f' ; frac:locus {lit(l)}'
                for v in a.get('var', []):
                    at += (f' ; frac:attestation [ a frac:Attestation ; frac:quotation {lit(v["text"], "xcl")} ;'
                           f' frac:observedIn <{BASE}/witness/{v["ms"].replace(".", "_")}> ]')
                if a.get('note'):
                    at += f' ; skos:note {lit(a["note"])}'
                for x in a.get('xref', []):
                    at += f' ; rdfs:seeAlso {iri(key(x["to"]))}'
                ft.append('  frac:attestation ' + at + ' ] ;')
            body.append(close(ft))
    out.append(close(t))
    out += body
    out += trans
    return '\n'.join(out)


def gloss_lits(it):
    g = '; '.join(it.get('gloss') or [])
    gd = '; '.join(it.get('gloss_de') or []) if it.get('gloss_de') else None
    if not g:
        return ''
    if gd and gd != g:
        return f'{lit(g, "fr")} , {lit(gd, "de")}'
    return lit(g)


def att_of(it):
    a = '[ a frac:Attestation'
    if it.get('text'):
        a += f' ; frac:quotation {lit(it["text"], "xcl")}'
    for l in it.get('loci', []):
        a += f' ; frac:locus {lit(l)}'
    return a + ' ]'


def ibody_entry_links(body):
    """entry-level triples for frames / multiword expressions created by items_ttl"""
    for b in body:
        m = re.match(r'(<[^>]+/frame[^>]+>) a synsem:SyntacticFrame', b)
        if m:
            yield f'  synsem:synBehavior {m.group(1)} ;'


def items_ttl(k, sid, n, items, E):
    """typed free lines of one sense -> (sense lines, extra blocks, translation blocks)"""
    st, body, trans = [], [], []
    comp = iri(k, 'c' + n)
    subs = []
    flat = []
    for it in items:
        flat.append(it)
        for sb in it.get('sub', []):
            sb.setdefault('type', it['type'])
            if it['type'] == 'translation' and 'gr' not in sb and it.get('gr'):
                sb['gr'] = it['gr']
            flat.append(sb)
    j = 0
    for it in flat:
        j += 1
        ty = it['type']
        gl = gloss_lits(it)
        if ty == 'note':
            st.append(f'  skos:note {lit(it["raw"])} ;')
        elif ty == 'nuance':
            ns = iri(k, f's{n}.{j}')
            subs.append(iri(k, f'c{n}.{j}'))
            b = [f'{ns} a ontolex:LexicalSense ;', f'  ontolex:isSenseOf {E} ;', f'  skos:broader {sid} ;']
            if gl:
                b.append(f'  skos:definition {gl} ;')
            if it.get('text') or it.get('loci'):
                b.append(f'  frac:attestation {att_of(it)} ;')
            body.append(close(b))
            c = [f'{iri(k, f"c{n}.{j}")} a lexicog:LexicographicComponent ;', f'  lexicog:describes {ns} ;']
            if it.get('text'):
                c.append(f'  lexicog:usageExample [ rdf:value {lit(it["text"], "xcl")} ] ;')
            body.append(close(c))
        elif ty == 'construction':
            fid = iri(k, f'frame{n}.{j}')
            pat = it.get('pattern', '')
            b = [f'{fid} a synsem:SyntacticFrame ;', f'  rdfs:label {lit(pat)} ;', f'  kun:inSense {sid} ;']
            if gl:
                b.append(f'  skos:definition {gl} ;')
            if it.get('text') or it.get('loci'):
                b.append(f'  frac:attestation {att_of(it)} ;')
            body.append(close(b))
            if S.ARM.search(pat) and ' ' in pat.strip() and '+' not in pat and '...' not in pat and '..' not in pat:
                mw = iri(k, f'mwe{n}.{j}')
                m = [f'{mw} a ontolex:MultiwordExpression ;',
                     f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(pat, "xcl")} ] ;',
                     f'  decomp:subterm {E} ;', f'  synsem:synBehavior {fid} ;']
                if gl:
                    m.append(f'  ontolex:sense [ a ontolex:LexicalSense ; skos:definition {gl} ] ;')
                body.append(close(m))
        elif ty == 'translation':
            gr = it.get('gr') or ''
            tr = f'[ a vartrans:Translation ; vartrans:source {sid}'
            if gr:
                tg = f'[ a ontolex:LexicalSense ; ontolex:isSenseOf [ a ontolex:LexicalEntry ; rdfs:label {lit(gr, "grc")} ]'
                if gl:
                    tg += f' ; skos:definition {gl}'
                tr += f' ;\n  vartrans:target {tg} ]'
            if it.get('text') or it.get('loci'):
                tr += f' ;\n  frac:attestation {att_of(it)}'
            trans.append(tr + ' ] .\n')
    if subs:
        body.append(close([f'{comp} a lexicog:LexicographicComponent ;', f'  lexicog:describes {sid} ;']
                          + [f'  lexicog:subComponent {c} ;' for c in subs]))
    return st, body, trans


def greek_items(gr):
    """'ποιῶ (30×), ἐργάζομαι (10×)' -> [('ποιῶ',30),('ἐργάζομαι',10)]; otherwise one item"""
    parts = S.split_top(gr, ',')
    items = []
    for p in parts:
        m = re.match(r'^(.*?)\s*\((\d+)×\)$', p)
        items.append((m.group(1), int(m.group(2))) if m else (p, None))
    if all(c for _, c in items) or len(items) == 1:
        return items
    return [(gr, None)]


def note(n):
    if n.get('de') and n['de'] != n['fr']:
        return [f'  skos:note {lit(n["fr"], "fr")} , {lit(n["de"], "de")} ;']
    return [f'  skos:note {lit(n["fr"])} ;']


def close(lines):
    lines[-1] = lines[-1].rstrip(' ;') + ' .'
    return '\n'.join(lines) + '\n'


def main():
    a = sys.argv[1:]
    out = None
    if a[:1] == ['--out']:
        out, a = a[1], a[2:]
    E = json.load(open('data/kun.json'))['entries']
    ents = [S.struct_entry(i, e) for i, e in enumerate(E)]
    import names
    tags = names.load(E)
    for e in ents:
        if e['hw'] in tags:
            e['nameType'] = tags[e['hw']]
    keys, seen = {}, {}
    for e in ents:
        k = key(e['hw'])
        if k in seen:
            k = f'{k}_p{e["page"][0] if e.get("page") else e["id"]}'
        seen[k] = 1
        keys[e['id']] = k
    sel = [e for e in ents if not a or e['hw'] in a]
    head = PFX
    if not a:
        head += (f'<{BASE}> a lime:Lexicon ;\n  lime:language "xcl" ;\n'
                 f'  dct:title "Künzle, Das altarmenische Evangelium. Teil II: Lexikon" ;\n'
                 f'  dct:creator "Beda O. Künzle" ;\n  dct:publisher "Peter Lang, Bern 1984" ;\n'
                 f'  dct:source "OCR LexEikôn" ;\n'
                 + ''.join(f'  lime:entry {iri(keys[e["id"]])} ;\n' for e in sel)).rstrip(' ;\n') + ' .\n\n'
    txt = head + '\n'.join(entry_ttl(e, keys) for e in sel)
    if out:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'w').write(txt)
        print(len(sel), 'entries ->', out, f'{len(txt)/1e6:.1f} MB')
    else:
        print(txt)


if __name__ == '__main__':
    main()
