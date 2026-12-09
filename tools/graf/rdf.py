#!/usr/bin/env python3
"""Graf 1954, Verzeichnis arabischer kirchlicher Termini (b-graf): export data/graf.json
to RDF Turtle, following OntoLex-Lemon as tools/che/rdf.py, tools/tch/rdf.py and tools/kun/rdf.py
(core + lexinfo + lime + lexicog + decomp; etymology: lemonEty).

usage: python3 tools/graf/rdf.py [--in graf.json] [--open 3] [--out data/lod/graf.ttl]
       python3 tools/graf/rdf.py --out data/lod/graf-full.ttl      (all pp. 1–120, for signed-in users)
  --open N: only the articles of pp. 1–N (the part shown without signing in; see GRAF_OPEN in index.html)

Model
  lime:Lexicon <…/graf>                       lime:language "ar"; German definitions of the book
  Article of a word (Fremd- und Lehnwörter, «nach ihrer Erscheinungsform geordnet», Vorwort p. III):
    ontolex:LexicalEntry <…/graf/e/{key}>     key = headword of LexEikôn (unvocalized; homonyms -2, -3 …);
                                              canonicalForm = the vocalized form of the book (@ar);
                                              ontolex:sense <…/s0> with skos:definition @de
  Article of a root («bei allen echtarabischen Wortformen ist die Wurzel zugrunde gelegt»):
    lexicog:Entry <…/graf/e/{key}>            graf:root @ar; lexicog:describes the terms of the article
  Terms of an article (the indented lines: تَأَنَّسَ Mensch werden; الصوم النينوى …):
    ontolex:LexicalEntry | ontolex:MultiwordExpression <…/graf/e/{key}/t{i}>
                                              canonicalForm @ar («~» replaced by the word it stands for,
                                              graf:asPrinted keeps the line of the book), own sense
                                              <…/t{i}/s0> with skos:definition @de; graf:inArticle the article,
                                              graf:term from the article; graf:senseNumber (1., 2. … of the book)
  ontolex:otherForm                           other forms printed in the line: plural (Pl. → lexinfo:number
                                              plural), variants (u./und …, graf:label "variant")
  graf:usedBy                                 the sigla of the book (Vorwort p. II): Ch. Chaldäer, K. Kopten,
                                              L. Lateiner, Ma. Maroniten, Me. Melchiten, N. Nestorianer,
                                              S. Syrer, m. moderner Sprachgebrauch -> <…/graf/vocab#Kopten> …
                                              (on the sense to which the siglum belongs)
  ety:etymology                               lemonEty: (< ܩܠܝܬܐ < κελλίον, κέλλα) -> EtyLink (etyLinkType
                                              "borrowing" for «<», "equivalent" for «=») -> Etymon @syc/@grc/@cop/
                                              @he/@la/@it/@fa …; a further «<» is the etymology of that etymon
  graf:note                                   the footnotes of the book (sources: Abū Qurra f. 195r …), @de
  rdfs:seeAlso / graf:xref                    siehe X, dasselbe wie X, vgl. X -> <…/graf/e/X> (or literal)
  graf:scan                                   <…/data/graf-scan/fNNN.webp#xywh=x,y,w,h> (pixels of the
                                              1200-px webp; one per page the article covers)
  dct:bibliographicCitation                   «Graf 1954, S. N»
  graf:doubtfulReading true                   a reading marked (?Lê)
"""
import json, re, sys, os, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/graf'
V = BASE + '/vocab#'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .
@prefix ety: <http://lari-datasets.ilc.cnr.it/lemonEty#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix graf: <""" + V + """> .

"""
SIGLA = {'Ch.': 'Chaldaer', 'K.': 'Kopten', 'L.': 'Lateiner', 'Ma.': 'Maroniten', 'Me.': 'Melchiten',
         'N.': 'Nestorianer', 'S.': 'Syrer', 'm.': 'modern'}
SIGLA_DE = {'Ch.': 'Chaldäer', 'K.': 'Kopten', 'L.': 'Lateiner', 'Ma.': 'Maroniten',
            'Me.': 'Melchiten (orthodoxe und katholische Anhänger des byzantinischen Ritus)',
            'N.': 'Nestorianer', 'S.': 'Syrer (Jakobiten und katholische Syrer)', 'm.': 'moderner Sprachgebrauch'}
LANGPFX = {'pers.': 'fa', 'ital.': 'it', 'arm.': 'hy', 'lat.': 'la', 'phön.': 'phn', 'griech.': 'grc',
           'syr.': 'syc', 'kopt.': 'cop', 'sah.': 'cop', 'boh.': 'cop', 'hebr.': 'he', 'franz.': 'fr', 'fr.': 'fr'}
HAR = re.compile(r'[\u064b-\u0652\u0670\u0640]')
AR = r'\u0600-\u06ff\u0660-\u0669'
ARW = re.compile(f'[{AR}]+(?:\\s*[{AR}]+)*')


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ')
    return f'"{s}"' + (f'@{lang}' if lang else '')


def bare(s):
    return HAR.sub('', s).replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ٱ', 'ا').strip()


def script(ch):
    o = ord(ch)
    if 0x0700 <= o <= 0x074f: return 'syc'
    if 0x2c80 <= o <= 0x2cff or 0x03e2 <= o <= 0x03ef: return 'cop'
    if 0x0370 <= o <= 0x03ff or 0x1f00 <= o <= 0x1fff: return 'grc'
    if 0x0590 <= o <= 0x05ff: return 'he'
    if 0x0600 <= o <= 0x06ff: return 'ar'
    if ch.isalpha(): return 'lat'
    return None


def runs(s):
    """split a chunk into runs of one script; returns [(lang, text)]"""
    out, cur, cl = [], '', None
    for ch in s:
        sc = script(ch)
        if sc is None:
            cur += ch
            continue
        if cl and sc != cl:
            out.append((cl, cur)); cur = ''
        cl = sc; cur += ch
    if cl:
        out.append((cl, cur))
    return [(l, t.strip(' ,;.')) for l, t in out if t.strip(' ,;.')]


def etym(s):
    """'< ܟܬܘܢܐ < κελλίον, κέλλα' -> [steps]: [(op, [(lang, form)], gloss, raw)]"""
    s = s.strip()
    if not s or s[0] not in '=<':
        return []
    parts = re.split(r'\s*([=<])\s*', s)[1:]
    steps = []
    for op, ch in zip(parts[0::2], parts[1::2]):
        gloss = re.findall(r'«([^»]*)»', ch)
        ch = re.sub(r'«[^»]*»', '', ch)
        ch = re.sub(r'\[([^\]]*)\]', r'\1', ch)          # [Αἴ]γυπτος, κανδηλ[αν]άπτης
        pre = None
        m = re.match(r'^(\w+\.)\s*', ch)
        if m and m.group(1) in LANGPFX or m and m.group(1) == 'Akk.':
            pre = m.group(1); ch = ch[m.end():]
        forms = []
        for l, t in runs(ch):
            if l == 'lat':
                if re.fullmatch(r'(?:sah|boh|Akk|u|und|vgl|Coll|Pl)\.?', t):
                    continue
                l = LANGPFX.get(pre, 'la')
            elif l == 'ar' and pre == 'pers.':
                l = 'fa'
            for w in re.split(r'\s*,\s*', t):
                if w:
                    forms.append((l, w))
        if forms:
            steps.append((op, forms, gloss, (op + ' ' + ch).strip()))
    return steps


def ety_ttl(target, steps, ind='  '):
    if not steps:
        return []
    out = []
    # first step: sources of the target; each following «<» step: sources of the first etymon before it
    cur = target
    chain = []
    for op, forms, gloss, raw in steps:
        srcs = []
        for l, f in forms:
            srcs.append(f'[ a ety:Etymon ; rdfs:label {lit(f, l)}'
                        + ''.join(f' ; graf:gloss {lit(g, "de")}' for g in gloss) + ' ]')
        typ = 'borrowing' if op == '<' else 'equivalent'
        chain.append((typ, srcs))
    # nested: the etymon of step i carries the etymology of step i+1
    def nest(i):
        typ, srcs = chain[i]
        if i + 1 < len(chain):
            nxt = nest(i + 1)
            first = srcs[0][:-2] + f' ; ety:etymology [ a ety:Etymology ; ety:hasEtyLink {nxt} ] ]'
            srcs = [first] + srcs[1:]
        return f'[ a ety:EtyLink ; ety:etyLinkType {lit(typ)} ; ety:etySource ' + ' , '.join(srcs) + ' ]'
    raw = ' '.join(s[3] for s in steps)
    out.append(f'{ind}ety:etymology [ a ety:Etymology ; ety:hasEtyLink {nest(0)} ; rdfs:comment {lit("(" + raw + ")")} ] ;')
    return out


def notes(s):
    """take footnotes out of s -> (s, [notes])"""
    N = [n.strip() for n in re.findall(r'\x0b\((.*?)\)\x0c', s)]
    s = re.sub(r'\s*\x0b\(.*?\)\x0c', '', s)
    return s, [n for n in N if not re.fullmatch(r'p\. [\d–]+', n)]


def clean(s):
    s = re.sub(r'\ue060([^\ue061]*)\ue061\s*\ue062[^\ue063]*\ue063', r'\1', s)   # editorial corrections: corrected reading
    return re.sub(r'\s+', ' ', s.replace('\x02', '').replace('\x03', '')).strip()


def sigla(s):
    out = []
    for g in re.findall(r'\(([^()]*)\)', s):
        for tok in re.split(r'[\s,;]+', g.strip()):
            if tok in SIGLA:
                if tok not in out:
                    out.append(tok)
            elif tok in ('—', '–', '-', ''):
                continue
            else:
                break
    return out


def plurals(s):
    """Arabic words after Pl. (and the u./und words that follow them)"""
    out = []
    for m in re.finditer(r'Pl\.\)?\s+((?:[%s]+(?:\s*\([^)]*\))?(?:\s*(?:,|u\.|und)\s*)?)+)' % AR, s):
        for w in re.findall(f'[{AR}]+', re.sub(r'\([^)]*\)', '', m.group(1))):
            out.append(w)
    return out


XREF = re.compile(r'(?:siehe|s\.|dasselbe wie|vgl\.|für|corrig\.)\s+((?:[%s]+\s?)+)' % AR)


class Out:
    def __init__(self, known):
        self.known, self.t = known, []

    def xrefs(self, s, t, ind='  '):
        for m in XREF.finditer(s):
            w = m.group(1).strip()
            k = self.known.get(bare(w))
            t.append(f'{ind}rdfs:seeAlso <{BASE}/e/{k}> ;' if k else f'{ind}graf:xref {lit(w, "ar")} ;')


def split_head(body, hw):
    """vocalized form printed before the definition (build() put it there) -> (form, rest)"""
    m = re.match(f'^([{AR}]+(?:\\s+[{AR}]+)*)\\s*(.*)$', body, re.S)
    if m and bare(m.group(1)) == bare(hw):
        return m.group(1), m.group(2)
    return hw, body


def split_term(a):
    """'1. قَسّ, قِسّ u. قسّيس (< ܩܫܝܫܐ), Pl. …' -> (number, canonical, etym, rest)"""
    num = None
    m = re.match(r'^(\d+)\.\s*', a)
    if m:
        num, a = m.group(1), a[m.end():]
    m = re.match(f'^([{AR}~ـ]+(?:\\s+[{AR}~ـ]+)*)', a)
    canon = m.group(1) if m else ''
    rest = a[len(canon):] if m else a
    return num, canon.strip(), rest


SKIP = {'u.', 'und', 'Pl.', 'Sg.', 'Adj.', 'auch', 'selten', 'häufiger', 'neben', 'vulgär',
        'oder', 'bzw.', 'Fem.', 'Sing.', 'Plur.', 'pl.'}


def split_def(s):
    """', قلّيّة (< ܩܠܝܬܐ), Pl. قلالى 1. Mönchszelle' -> (forms printed before the definition, definition)"""
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in ' ,;—–':
            i += 1; continue
        if c == '(':
            d, j = 0, i
            while j < n:
                d += (s[j] == '(') - (s[j] == ')'); j += 1
                if d == 0: break
            i = j; continue
        m = re.match(r'\S+', s[i:])
        w = m.group(0).rstrip(',;')
        if re.match(f'^[{AR}~]', w) or w in SKIP or re.fullmatch(r'\(?[A-Z][a-z]?\.\)?', w) and w.strip('()') in SIGLA:
            i += m.end(); continue
        break
    return s[:i].strip(' ,;'), s[i:].strip()


def first_ety(s):
    m = re.search(r'\(\s*([=<][^()]*(?:\([^()]*\)[^()]*)*)\)', s)
    return etym(m.group(1)) if m else []


def variants(rest):
    out = []
    r = re.sub(r'\([^()]*\)', '', rest)
    r = re.split(r'Pl\.', r)[0]
    for m in re.finditer(f'(?:^|,|\\bu\\.|\\bund\\b|\\bauch\\b|\\bneben\\b|\\bhäufiger\\b|\\bselten\\b)\\s*([{AR}]+(?:\\s+[{AR}]+)*)', r):
        out.append(m.group(1))
    return out


def main(argv):
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(ROOT, 'data', 'lod', 'graf.ttl')
    src = argv[argv.index('--in') + 1] if '--in' in argv else os.path.join(ROOT, 'data', 'graf.json')
    D = json.load(open(src, encoding='utf-8'))
    E = D['entries']
    upto = int(argv[argv.index('--open') + 1]) if '--open' in argv else None
    if upto:
        E = [e for e in E if int(re.search(r'\x0bp\. (\d+)', e[1]).group(1)) <= upto]
    cnt = collections.Counter()
    K = []
    for hw, _ in E:
        cnt[hw] += 1
        k = hw.replace(' ', '_').replace('/', '_')
        K.append(k + (f'-{cnt[hw]}' if cnt[hw] > 1 else ''))
    known = {}
    for (hw, _), k in zip(E, K):
        known.setdefault(bare(hw), k)
    O = Out(known)
    ttl, lex_entries, nterms, nety = [], [], 0, 0
    for (hw, text), k in zip(E, K):
        A = f'<{BASE}/e/{k}>'
        lines = text.split('\n')
        meta = [l for l in lines if l.startswith('\x0bp.') or '\x12' in l]
        body = [l for l in lines if l not in meta]
        pages = re.findall(r'\x0bp\. ([\d–]+)\x0c', text)
        scans = []
        for m in re.finditer(r'\x12(.*?)\x13', text):
            for sg in m.group(1).split(';'):
                pg, r = sg.split(':'); x0, y0, x1, y1 = [int(v) * 1.2 for v in r.split(',')]
                scans.append(f'<{SITE}/data/graf-scan/{pg}.webp#xywh={round(x0)},{round(y0)},{round(x1 - x0)},{round(y1 - y0)}>')
        main_lines = [l for l in body if not l.startswith('\x04')]
        ex = [l for l in body if l.startswith('\x04')]
        doubt = '(?Lê)' in text
        is_root = not main_lines and ex
        t = []
        head_form = hw
        if is_root:
            t.append(f'{A} a lexicog:Entry ;')
            t.append(f'  rdfs:label {lit(hw, "ar")} ;')
            t.append(f'  graf:root {lit(hw, "ar")} ;')
        else:
            lex_entries.append(A)
            mb = ' '.join(main_lines)
            mb, N = notes(mb)
            head_form, rest = split_head(mb, hw)
            rest = clean(rest)
            kind = 'ontolex:MultiwordExpression' if ' ' in bare(head_form) else 'ontolex:LexicalEntry'
            t.append(f'{A} a {kind} ;')
            t.append(f'  rdfs:label {lit(head_form, "ar")} ;')
            t.append(f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(head_form, "ar")} ] ;')
            if head_form != hw:
                t.append(f'  graf:header {lit(hw, "ar")} ;')
            fp0, _ = split_def(rest)
            for v in variants(fp0):
                if bare(v) != bare(head_form):
                    t.append(f'  ontolex:otherForm [ a ontolex:Form ; ontolex:writtenRep {lit(v, "ar")} ; graf:label "variant" ] ;')
            for p in plurals(fp0):
                t.append(f'  ontolex:otherForm [ a ontolex:Form ; ontolex:writtenRep {lit(p, "ar")} ; lexinfo:number lexinfo:plural ] ;')
            forms_part, rest = split_def(rest)
            st = first_ety(forms_part)
            if forms_part:
                t.append(f'  graf:formsAsPrinted {lit(forms_part)} ;')
            if st:
                nety += 1
            t += ety_ttl(A, st)
            O.xrefs(rest, t)
            for n in N:
                t.append(f'  graf:note {lit(clean(n), "de")} ;')
            S = f'<{BASE}/e/{k}/s0>'
            t.append(f'  ontolex:sense {S} ;')
            sl = [f'{S} a ontolex:LexicalSense ;', f'  skos:definition {lit(rest, "de")} ;']
            for g in sigla(rest):
                sl.append(f'  graf:usedBy graf:{SIGLA[g]} ;')
            sl[-1] = sl[-1][:-2] + ' .'
        # terms of the article
        prev = bare(head_form).split()[0] if head_form else hw
        terms, terms_txt = [], []
        for i, l in enumerate(ex, 1):
            m = re.match(r'^\x04(.*?)\x06(.*?)\x07(.*?)\x05$', l, re.S)
            lab, a, b = m.groups()
            a, Na = notes(a)
            b, Nb = notes(b)
            a, b, lab = clean(a), clean(b), clean(lab)
            num, canon, rest = split_term(a)
            if not canon:
                continue
            asp = canon
            if '~' in canon:
                canon = re.sub(r'\s*~\s*', f' {prev} ', canon).strip()
            else:
                prev = canon.split()[0]
            Tm = f'<{BASE}/e/{k}/t{i}>'
            terms.append(Tm); lex_entries.append(Tm); nterms += 1
            kind = 'ontolex:MultiwordExpression' if ' ' in canon else 'ontolex:LexicalEntry'
            u = [f'{Tm} a {kind} ;', f'  rdfs:label {lit(canon, "ar")} ;',
                 f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(canon, "ar")} ] ;',
                 f'  graf:inArticle {A} ;']
            if asp != canon or rest.strip():
                u.append(f'  graf:asPrinted {lit((lab + " " if lab else "") + a, "ar")} ;')
            if lab:
                u.append(f'  graf:label {lit(lab)} ;')
            if num:
                u.append(f'  graf:senseNumber {num} ;')
            for v in variants(rest):
                if bare(v) != bare(canon):
                    u.append(f'  ontolex:otherForm [ a ontolex:Form ; ontolex:writtenRep {lit(v, "ar")} ; graf:label "variant" ] ;')
            for p in plurals(rest) + plurals(lab + ' ' + b if b.startswith('Pl') else ''):
                u.append(f'  ontolex:otherForm [ a ontolex:Form ; ontolex:writtenRep {lit(p, "ar")} ; lexinfo:number lexinfo:plural ] ;')
            st = first_ety(rest)
            if st:
                nety += 1
            u += ety_ttl(Tm, st)
            O.xrefs(b, u)
            for n in Na + Nb:
                u.append(f'  graf:note {lit(clean(n), "de")} ;')
            TS = f'<{BASE}/e/{k}/t{i}/s0>'
            u.append(f'  ontolex:sense {TS} ;')
            u[-1] = u[-1][:-2] + ' .'
            us = [f'{TS} a ontolex:LexicalSense ;', f'  skos:definition {lit(b, "de")} ;']
            for g in sigla(a + ' ' + b):
                us.append(f'  graf:usedBy graf:{SIGLA[g]} ;')
            us[-1] = us[-1][:-2] + ' .'
            terms_txt.append('\n'.join(u) + '\n' + '\n'.join(us))
        for x in terms:
            t.append(f'  {"lexicog:describes" if is_root else "graf:term"} {x} ;')
        for p in pages:
            t.append(f'  dct:bibliographicCitation {lit("Graf 1954, S. " + p)} ;')
        for s in scans:
            t.append(f'  graf:scan {s} ;')
        if doubt:
            t.append('  graf:doubtfulReading true ;')
        t[-1] = t[-1][:-2] + ' .'
        block = '\n'.join(t)
        if not is_root:
            block += '\n' + '\n'.join(sl)
        ttl.append(block + ('\n' + '\n'.join(terms_txt) if terms_txt else '') + '\n')
    voc = []
    for s, n in SIGLA.items():
        voc.append(f'graf:{n} a skos:Concept ; skos:notation {lit(s)} ; skos:prefLabel {lit(SIGLA_DE[s], "de")} .')
    head = [f'<{BASE}> a lime:Lexicon ;', '  lime:language "ar" ;',
            '  dct:language <http://lexvo.org/id/iso639-3/arb> , <http://lexvo.org/id/iso639-3/deu> ;',
            '  dct:title "Verzeichnis arabischer kirchlicher Termini"@de ;',
            '  dct:creator "Georg Graf" ;',
            '  dct:publisher "Louvain, L. Durbecq, 1954 (CSCO 147, Subsidia 8; 2. Auflage)" ;',
            f'  dct:source "OCR LexEikôn, pp. 1–{upto or 120}" ;', '  dct:rights "© CSCO" ;',
            f'  lime:lexicalEntries {len(lex_entries)} ;']
    head += [f'  lime:entry {x} ;' for x in lex_entries]
    head[-1] = head[-1][:-2] + ' .'
    txt = PFX + '\n'.join(head) + '\n\n' + '\n'.join(voc) + '\n\n' + '\n'.join(ttl)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(txt)
    print(f'{len(E)} articles, {len(lex_entries)} lexical entries ({nterms} terms), {nety} etymologies -> {os.path.relpath(out, ROOT)}')


if __name__ == '__main__':
    main(sys.argv[1:])
