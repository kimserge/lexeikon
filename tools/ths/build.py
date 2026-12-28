#!/usr/bin/env python3
"""R. Payne Smith, Thesaurus Syriacus (b-ths): build the cards, the structured model and the RDF
from the column sources, for signed-in users only (private repository kimserge/collexeikon).

usage: python3 tools/ths/build.py COLLEXEIKON_DIR [-n]
  reads   COLLEXEIKON/lexeikon/ths-src/cNNNN.txt   (one file per page = two columns; NNNN = first column)
  writes  COLLEXEIKON/lexeikon/ths.json.gz         cards for the app (GET /priv/ths.json)
          COLLEXEIKON/lexeikon/ths-struct.json     model
          COLLEXEIKON/lexeikon/ths.ttl.gz          OntoLex-Lemon RDF (GET /priv/ths.ttl)
  page images: COLLEXEIKON/lexeikon/ths-scan/rNNNN.webp (1400 px wide, 4 grey levels; GET /priv/ths-scan/rNNNN.webp)

Source format (as tools/psm/build.py; '#' = comment):
  = <headword> | <col or col–col>      homonyms numbered by LexEikôn: 1.ܘ, 2.ܘ
  H <header>            headword with the vowels of the book, and its forms
  P <labels> {{etym}}   grammar (m., f., adj. …), cognates and etyma in {{…}}
  G <text>              running text of the article (one paragraph of the book, or one division)
  G#<n>) <text>         numbered division of the book (1) 2) … α) β) …) = a sense
  L <text>              «Ap. lexx.»: extracts from the native lexica (Bar Ali, Bar Bahlul, Karmsedinoyo)
  S <scan>              fragments: rCCCC:x0,y0,x1,y1;… (thousandths of the page width)
  _…_ = italics of the book (the Latin gloss); ⟨?⟩ doubtful reading; ⟨…⟩ quotation not yet transcribed.
The text is kept as in the book: glosses, Greek, references with their sigla.
"""
import gzip, glob, json, os, re, sys

SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/ths'
I0, I1 = '\ue0b6', '\ue0b7'            # italics of the book (Latin gloss): <i class="lg"> in the app


def parse(path):
    blocks, cur = [], None
    for ln in open(path, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if not ln.strip() or ln.startswith('#'):
            continue
        tag, _, rest = ln.partition(' ')
        if tag == '=':
            hw, _, pg = rest.partition('|')
            a, _, b = pg.strip().partition('–')
            cur = {'hw': hw.strip(), 'col': [int(a), int(b or a)], 'lines': []}
            blocks.append(cur)
        else:
            cur['lines'].append((tag, rest))
    return blocks


ital = lambda s: re.sub(r'_([^_]+)_', I0 + r'\1' + I1, s)
plain = lambda s: re.sub(r'_([^_]+)_', r'\1', s)


def card(b):
    out = []
    for tag, rest in b['lines']:
        if tag == 'H':
            out.append(rest)
        elif tag == 'P':
            ety = re.findall(r'\{\{(.*?)\}\}', rest)
            out.append('\x0e' + re.sub(r'\{\{(.*?)\}\}', '\x10\\1\x11', rest) + '\x0f' if ety else '\x02' + rest + '\x03')
        elif tag.startswith('G#'):
            n, _, txt = tag[2:].partition(')')
            out.append('\x02' + n + ')\x03 ' + ital(rest))
        elif tag == 'G':
            out.append(ital(rest))
        elif tag == 'L':
            out.append('\x02Ap. lexx.\x03 ' + ital(re.sub(r'^Ap\. lexx\.\s*', '', rest)))
    a, c = b['col']
    sc = ';'.join(rest for tag, rest in b['lines'] if tag == 'S')
    out += ['', '\x0bcol. ' + (str(a) if a == c else f'{a}–{c}') + '\x0c' + (f'\x12{sc}\x13' if sc else '')]
    return '\n'.join(out)


def struct(b):
    hw = re.sub(r'^\d+\.', '', b['hw'])
    n = re.match(r'(\d+)\.', b['hw'])
    e = {'hw': hw, 'n': int(n.group(1)) if n else 0, 'col': b['col'], 'header': '', 'gram': '', 'etym': [], 'senses': [], 'lexx': [], 'scan': []}
    for tag, rest in b['lines']:
        if tag == 'H':
            e['header'] = rest
        elif tag == 'P':
            e['etym'] = re.findall(r'\{\{(.*?)\}\}', rest); e['gram'] = re.sub(r'\{\{(.*?)\}\}', r'\1', rest)
        elif tag.startswith('G'):
            e['senses'].append({'n': tag[2:] if tag.startswith('G#') else '', 'text': plain(rest),
                                'gloss': re.findall(r'_([^_]+)_', rest)})
        elif tag == 'L':
            e['lexx'].append(rest)
        elif tag == 'S':
            e['scan'] += rest.split(';')
    return e


def q(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ') + '"'


def rdf(S):
    key = lambda e: e['hw'] + (f"-{e['n']}" if e['n'] else '')
    o = ["""@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix ety: <http://lari-datasets.ilc.cnr.it/lemonEty#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix ths: <""" + BASE + """/vocab#> .
""", f'<{BASE}> a lime:Lexicon ;\n  lime:language "syc" ;\n  dct:language <http://lexvo.org/id/iso639-3/syc> , <http://lexvo.org/id/iso639-3/lat> ;\n'
         '  dct:title "Thesaurus Syriacus"@la ;\n  dct:creator "R. Payne Smith" ;\n  dct:publisher "Oxonii: e typographeo Clarendoniano, 1879–1901" ;\n'
         '  dct:source "LexEikôn: read from the scans of archive.org" ;\n  dct:rights "public domain" ;\n'
         f'  lime:lexicalEntries {len(S)} ;\n' + ' ;\n'.join(f'  lime:entry <{BASE}/e/{key(e)}>' for e in S) + ' .\n']
    for e in S:
        u = f'{BASE}/e/{key(e)}'
        a, c = e['col']
        l = [f'<{u}> a ontolex:LexicalEntry ;', f'  ontolex:canonicalForm <{u}/lemma> ;', f'  rdfs:label {q(e["hw"])}@syc ;',
             f'  ths:column {q(str(a) if a == c else f"{a}–{c}")} ;']
        if e['gram']:
            l.append(f'  ths:grammar {q(e["gram"])} ;')
        for x in e['etym']:
            l.append(f'  ety:etymology [ a ety:Etymology ; ety:etymon [ a ety:Etymon ; rdfs:label {q(x)} ] ] ;')
        for i, s in enumerate(e['senses']):
            l.append(f'  ontolex:sense <{u}/s{i}> ;')
        for x in e['lexx']:
            l.append(f'  ths:lexica {q(x)} ;')
        for sg in e['scan']:
            p, r = sg.split(':'); x0, y0, x1, y1 = (round(int(v) * 1.4) for v in r.split(','))
            l.append(f'  ths:scan <{SITE}/priv/ths-scan/{p}.webp#xywh={x0},{y0},{x1 - x0},{y1 - y0}> ;')
        l[-1] = l[-1][:-1] + '.'
        o.append('\n'.join(l))
        o.append(f'<{u}/lemma> a ontolex:Form ; ontolex:writtenRep {q(e["hw"])}@syc' + (f' , {q(e["header"])}@syc' if e['header'] and e['header'] != e['hw'] else '') + ' .')
        for i, s in enumerate(e['senses']):
            t = [f'<{u}/s{i}> a ontolex:LexicalSense ;'] + ([f'  ths:division {q(s["n"])} ;'] if s['n'] else [])
            t += [f'  skos:definition {q(g)}@la ;' for g in s['gloss']] + [f'  ths:text {q(s["text"])} .']
            o.append('\n'.join(t))
    return '\n\n'.join(o) + '\n'


def main(a):
    col = os.path.join(a[0], 'lexeikon')
    blocks = [b for f in sorted(glob.glob(os.path.join(col, 'ths-src', 'c*.txt'))) for b in parse(f)]
    S = [struct(b) for b in blocks]
    D = {'id': 'b-ths', 'name': 'R. Payne Smith, Thesaurus Syriacus', 'lang': 'syr',
         'entries': [[re.sub(r'^\d+\.', '', b['hw']), card(b), 'syr'] for b in blocks]}
    if '-n' in a:
        for h, t, _ in D['entries']:
            print('────', h); print(re.sub(r'[\x02\x03\x0b\x0c\x0e\x0f\x10\x11\ue0b6\ue0b7]', '', t.split('\x12')[0]))
        return
    with gzip.GzipFile(os.path.join(col, 'ths.json.gz'), 'wb', 9, mtime=0) as g:
        g.write(json.dumps(D, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
    json.dump(S, open(os.path.join(col, 'ths-struct.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    with gzip.GzipFile(os.path.join(col, 'ths.ttl.gz'), 'wb', 9, mtime=0) as g:
        g.write(rdf(S).encode('utf-8'))
    q_ = sum(t.count('⟨?⟩') for _, t, _ in D['entries']); m = sum(t.count('⟨…⟩') for _, t, _ in D['entries'])
    print(f'{len(S)} articles, col. {S[0]["col"][0]}–{S[-1]["col"][1]}; doubtful ⟨?⟩ {q_}, not transcribed ⟨…⟩ {m}')


if __name__ == '__main__':
    main(sys.argv[1:])
