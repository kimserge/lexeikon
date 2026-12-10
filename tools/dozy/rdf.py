#!/usr/bin/env python3
"""Dozy 1881, Supplément aux dictionnaires arabes (b-dozy): export data/dozy.json to RDF Turtle,
following OntoLex-Lemon as tools/che/rdf.py and tools/graf/rdf.py (core + lexinfo + lime + lexicog; etymology: lemonEty).

usage: python3 tools/dozy/rdf.py [--in data/dozy.json] [--out data/lod/dozy.ttl]

Model
  lime:Lexicon <…/lod/dozy>                   lime:language "ar"; French definitions of the book
  Article of a word (آتوا, أبريق …):
    ontolex:LexicalEntry <…/dozy/e/{key}>    key = headword of LexEikôn (unvocalized; homonyms -2, -3 …);
                                             canonicalForm = the form as printed (vowels only where printed, @ar)
  Article of a root (ابر., ابن. …: a root line followed by the words of the root):
    lexicog:Entry <…/dozy/e/{key}>           dozy:root @ar; lexicog:describes the words of the root
  Words of the root (أَبْرَة, إِبْرَة, ابو بريص …):
    ontolex:LexicalEntry | ontolex:MultiwordExpression <…/e/{key}/f{i}>
                                             canonicalForm @ar; dozy:inArticle the article
  Senses                                     one per meaning of the book (the meanings separated by «—»):
                                             <…/s{n}> skos:definition @fr (the text of the book, references
                                             included); dozy:stem "II" … "X" for the derived stems of a verb
  dozy:source                                each reference of the sense (Bc, Bait. I, 16 a, Gl. Esp. 57 …):
                                             a blank node with dozy:siglum <…/dozy/source#Bait> (the author or
                                             work, cf. the «Liste des auteurs cités») and dozy:locus "I, 16 a"
  ety:etymology                              lemonEty: language labels of the book ((berb.), (esp.), (pers.),
                                             (turc), (grec), (roman), (latin)) -> EtyLink etyLinkType "borrowing"
                                             -> Etymon (ety:language; label @grc when a Greek word is printed)
  dozy:scan                                  <…/data/dozy-scan/d1NNNN.webp#xywh=x,y,w,h> (pixels of the 1200-px
                                             page image; one per column the article covers)
  dct:bibliographicCitation                  «Dozy 1881, I, p. N»
  ontolex:otherForm [ dozy:variantSpelling ]  second spelling given with «ou»/«et» right after the form (مُوَرَّب ou مُوَرَّبِى)
  dozy:doubtfulReading true                  form marked ⟨?⟩ (to be checked against the scan in ColLexEikôn)
"""
import json, re, sys, os, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/dozy'
V = BASE + '/vocab#'
SRC = BASE + '/source#'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .
@prefix ety: <http://lari-datasets.ilc.cnr.it/lemonEty#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix dozy: <""" + V + """> .
@prefix src: <""" + SRC + """> .

"""
LANG = {'berb.': 'ber', 'esp.': 'es', 'pers.': 'fa', 'turc': 'tr', 'grec': 'grc', 'roman': 'roa', 'latin': 'la',
        'lat.': 'la', 'port.': 'pt', 'copte': 'cop', 'syr.': 'syc', 'mongol': 'xng'}
STEMS = {'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI'}
HAR = re.compile(r'[\u064b-\u0652\u0670\u0640]')
GRK = re.compile(r'[\u0370-\u03ff\u1f00-\u1fff]+(?:\s+[\u0370-\u03ff\u1f00-\u1fff]+)*')
LOC = re.compile(r'^((?:1001 N\.)?.*?)[\s,]*((?:\b[IVX]+,\s*)?(?:(?<![A-Za-z])p\.\s*)?(?<![\w.])\d.*)?$')


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ').strip()
    return f'"{s}"' + (f'@{lang}' if lang else '')


VAR = re.compile(r'\s*,?\s*\x02(?:et|ou)\x03 \x06([^\x07]*)\x07')


def take_vars(line, pos):
    """مُوَرَّب ou مُوَرَّبِى: second spellings right after the form -> ([forms], position after them)"""
    out = []
    while (v := VAR.match(line, pos)):
        out.append(v.group(1).replace('⟨?⟩', '')); pos = v.end()
    return out, pos


def other_forms(vs):
    return ['  ontolex:otherForm ' + ', '.join(f'[ ontolex:writtenRep {lit(v, "ar")} ; dozy:variantSpelling true ]' for v in vs)] if vs else []


def clean(s):
    s = s.replace('⟨?⟩', '')
    s = re.sub(r'\x0bp\.[^\x0c]*\x0c|\x12[^\x13]*\x13', '', s)
    return re.sub(r'[\x02\x03\x06\x07\x0b\x0c\ue050]', '', s).strip()


def slug(s):
    return re.sub(r'[^A-Za-z0-9]+', '_', s.translate(str.maketrans('âàäéèêëîïôöûüçÂÉÎÔÛ', 'aaaeeeeiioouucAEIOU'))).strip('_') or 'x'


def refs(line):
    out = []
    for r in re.findall(r'\x0b([^\x0c]*)\x0c', line):
        if r.startswith('p. ') and r[3:4].isdigit(): continue
        m = LOC.match(r.strip())
        sig, loc = (m.group(1) or r).strip(' ,'), (m.group(2) or '').strip()
        if not sig: sig, loc = r, ''
        sig = sig.strip('() ')
        if not re.search(r'[A-Za-z]{2}', sig): continue
        out.append((sig, loc))
    return out


def labels(line):
    return [x.strip('() ') for x in re.findall(r'\x02\(([^\x03]*)\x03', line)]


def main(a):
    src = a[a.index('--in') + 1] if '--in' in a else os.path.join(ROOT, 'data', 'dozy.json')
    out = a[a.index('--out') + 1] if '--out' in a else os.path.join(ROOT, 'data', 'lod', 'dozy.ttl')
    D = json.load(open(src, encoding='utf-8'))
    T = [PFX, f'<{BASE}> a lime:Lexicon ;\n  lime:language "ar" ;\n  dct:title {lit("Dozy, Supplément aux dictionnaires arabes", "fr")} ;\n'
              f'  dct:creator "Reinhart Dozy" ;\n  dct:issued "1881" ;\n  dct:publisher "E. J. Brill, Leyde" ;\n'
              f'  dct:description {lit("Transcription LexEikôn (en cours) avec fragments du scan; définitions françaises du livre.", "fr")} .\n\n']
    seen = collections.Counter(); sig_used = {}; n_ent = n_sense = n_ety = 0
    entries = []

    def sense_block(uri, lines, stem_ok=True):
        nonlocal n_sense
        o = []; k = 0
        for ln in lines:
            txt = clean(ln)
            if not txt: continue
            k += 1; n_sense += 1
            su = f'{uri}/s{k}'
            p = [f'<{su}> a ontolex:LexicalSense', f'  skos:definition {lit(txt, "fr")}']
            m = re.match(r'^(?:\x06[^\x07]*\x07\s*)?\x02([IVX]+)\x03', ln)
            if stem_ok and m and m.group(1) in STEMS: p.append(f'  dozy:stem "{m.group(1)}"')
            for sig, loc in refs(ln):
                sid = slug(sig); sig_used[sid] = sig
                p.append(f'  dozy:source [ dozy:siglum src:{sid}' + (f' ; dozy:locus {lit(loc)}' if loc else '') + ' ]')
            o.append(' ;\n'.join(p) + ' .\n')
        return k, o

    def ety_block(uri, lines):
        nonlocal n_ety
        o = []; links = []
        lab = [l for ln in lines for l in labels(ln)]
        grk = [g for ln in lines for g in GRK.findall(clean(ln))]
        for i, l in enumerate(dict.fromkeys(lab)):
            lg = LANG.get(l)
            if not lg: continue
            n_ety += 1; e = f'{uri}/ety{i + 1}'
            et = f'<{e}/etymon> a ety:Etymon ;\n  ety:language "{lg}"' + (f' ;\n  rdfs:label {lit(grk[0], "grc")}' if lg == 'grc' and grk else '') + ' .\n'
            o.append(f'<{e}> a ety:EtyLink ;\n  ety:etyLinkType "borrowing" ;\n  ety:etySource <{e}/etymon> ;\n  ety:etyTarget <{uri}> .\n' + et)
            links.append(f'<{e}>')
        return links, o

    for hw, txt in D['entries']:
        seen[hw] += 1
        key = hw.replace(' ', '_') + ('' if seen[hw] == 1 else f'-{seen[hw]}')
        uri = f'{BASE}/e/{key}'
        pg = re.search(r'\x0bp\. ([^\x0c]*)\x0c', txt).group(1)
        scan = re.search(r'\x12([^\x13]*)\x13', txt)
        lines = [l for l in txt.split('\n') if not l.startswith('\x0bp.')]
        main_l, subs = [], []
        for l in lines:
            if l.startswith('\ue050\x06'):
                subs.append([l[1:]])
            elif l.startswith('\ue050') and subs:
                subs[-1].append(l[1:])
            else:
                main_l.append(l)
        m = re.match(r'^\x06([^\x07]*)\x07', main_l[0])
        form = m.group(1) if m else hw
        doubt = '⟨?⟩' in form; form = form.replace('⟨?⟩', '')
        mvars, mend = take_vars(main_l[0], m.end()) if m else ([], 0)
        first_rest = clean(main_l[0][mend:] if m else main_l[0])
        is_root = not first_rest and len(main_l) == 1 and subs
        o = []
        scans = []
        if scan:
            for fr in scan.group(1).split(';'):
                p, c = fr.split(':'); x0, y0, x1, y1 = [round(int(v) * 1.2) for v in c.split(',')]
                scans.append(f'<{SITE}/data/dozy-scan/{p}.webp#xywh={x0},{y0},{x1 - x0},{y1 - y0}>')
        cite = f'Dozy 1881, I, p. {pg}'
        if is_root:
            p = [f'<{uri}> a lexicog:Entry', f'  dozy:root {lit(form, "ar")}', f'  rdfs:label {lit(form, "ar")}']
        else:
            n_ent += 1
            mw = ' ' in form.strip()
            p = [f'<{uri}> a ontolex:' + ('MultiwordExpression' if mw else 'LexicalEntry') + ', lexicog:Entry',
                 f'  ontolex:canonicalForm [ ontolex:writtenRep {lit(form, "ar")} ]', f'  rdfs:label {lit(form, "ar")}']
            if doubt: p.append('  dozy:doubtfulReading true')
            p += other_forms(mvars)
            ml = [main_l[0][mend:] if m else main_l[0]] + main_l[1:]
            k, so = sense_block(uri, ml)
            if k: p.append('  ontolex:sense ' + ', '.join(f'<{uri}/s{j + 1}>' for j in range(k)))
            o += so
            links, eo = ety_block(uri, ml)
            if links: p.append('  ety:etymology ' + ', '.join(links))
            o += eo
        desc = []
        for i, sb in enumerate(subs):
            fm = re.match(r'^\x06([^\x07]*)\x07', sb[0]); f = fm.group(1); su = f'{uri}/f{i + 1}'
            fd = '⟨?⟩' in f; f = f.replace('⟨?⟩', '')
            n_ent += 1; desc.append(f'<{su}>')
            svars, send = take_vars(sb[0], fm.end())
            sl = [sb[0][send:]] + sb[1:]
            q = [f'<{su}> a ontolex:' + ('MultiwordExpression' if ' ' in f.strip() else 'LexicalEntry'),
                 f'  ontolex:canonicalForm [ ontolex:writtenRep {lit(f, "ar")} ]', f'  rdfs:label {lit(f, "ar")}',
                 f'  dozy:inArticle <{uri}>', f'  dct:bibliographicCitation {lit(cite)}'] + (['  dozy:doubtfulReading true'] if fd else []) + \
                other_forms(svars)
            k, so = sense_block(su, sl)
            if k: q.append('  ontolex:sense ' + ', '.join(f'<{su}/s{j + 1}>' for j in range(k)))
            links, eo = ety_block(su, sl)
            if links: q.append('  ety:etymology ' + ', '.join(links))
            o.insert(0, ' ;\n'.join(q) + ' .\n'); o += so + eo
        if desc: p.append('  lexicog:describes ' + ', '.join(desc))
        p.append(f'  dct:bibliographicCitation {lit(cite)}')
        if scans: p.append('  dozy:scan ' + ', '.join(scans))
        p.append(f'  lime:entryOf <{BASE}>' if not is_root else f'  dct:isPartOf <{BASE}>')
        T.append(' ;\n'.join(p) + ' .\n' + ''.join(o) + '\n')
        entries.append(uri)
    T.append('# sources (sigla of the book; to be linked to the «Liste des auteurs cités», vol. I, p. VII ff.)\n')
    for sid, sig in sorted(sig_used.items()):
        T.append(f'src:{sid} a dozy:Source ;\n  rdfs:label {lit(sig)} .\n')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(''.join(T))
    print(f'{len(D["entries"])} articles, {n_ent} lexical entries, {n_sense} senses, {len(sig_used)} sources, {n_ety} etymologies -> {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main(sys.argv[1:])
