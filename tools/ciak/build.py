"""Ciakciak, Dizionario armeno-italiano (Venezia 1837) -> data/ciak.json, data/ciak-struct.json, data/lod/ciak.ttl

Source: tools/ciak/src/pNNNN.txt (NNNN = printed page), one block per entry:
    = headword | a 865-5410 ; b 240-550 [| cont | cont-next]
    main line (as printed, abbreviations expanded)
    — sub-sense / phrase line …
Columns a/b/c, y = pixel rows of the page scan (4099 px wide). Italian = Latin-script runs.

usage: python3 tools/ciak/build.py            (all pages)
"""
import glob, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
BASE = 'https://kimserge.github.io/lexeikon/lod/ciak'
SCAN = 'https://kimserge.github.io/lexeikon/data/ciak-scan'
PAGE_W = 4099
COLX = {'a': (280, 1450), 'b': (1440, 2625), 'c': (2615, 3800)}
LAT = re.compile(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'’ ,;.\-]*[A-Za-zÀ-ÿ.]|[A-Za-zÀ-ÿ]")
GRAM = {'ա.': 'ածական', 'գ.': 'գոյական', 'գոյ.': 'գոյական', 'մ.': 'մակբայ', 'ն.': 'ներգործական', 'չ.': 'չէզոք'}


def blocks():
    for f in sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt'))):
        page = int(re.search(r'p(\d+)', os.path.basename(f)).group(1))
        cur = None
        for ln in open(f, encoding='utf-8'):
            ln = ln.rstrip('\n')
            if ln.startswith('#'):
                continue
            if ln.startswith('= '):
                if cur:
                    yield cur
                hw, pos, *flags = [x.strip() for x in ln[2:].split('|')]
                segs = []
                for sg in pos.split(';'):
                    col, ys = sg.split()
                    y0, y1 = map(int, ys.split('-'))
                    segs.append((col, y0, y1))
                cur = {'hw': hw, 'page': page, 'segs': segs, 'flags': flags, 'lines': []}
            elif ln.strip() and cur:
                cur['lines'].append(ln.strip())
        if cur:
            yield cur


def scanref(b):
    out = []
    for col, y0, y1 in b['segs']:
        x0, x1 = COLX[col]
        k = 1000 / PAGE_W
        out.append('q%04d:%d,%d,%d,%d' % (b['page'], x0 * k, max(0, y0 - 15) * k, x1 * k, (y1 + 15) * k))
    return ';'.join(out)


def split_line(t):
    """Armenian / Italian runs of one printed line."""
    parts, last = [], 0
    for m in LAT.finditer(t):
        a = t[last:m.start()]
        if a.strip():
            parts.append(('hy', a.strip()))
        parts.append(('it', m.group(0).strip()))
        last = m.end()
    if t[last:].strip():
        parts.append(('hy', t[last:].strip()))
    # merge runs: "(…)" etc.
    out = []
    for k, v in parts:
        if out and out[-1][0] == k:
            out[-1] = (k, out[-1][1] + ' ' + v)
        else:
            out.append((k, v))
    return out


def sense_of(line, hw):
    sub = line.startswith('— ')
    t = line[2:] if sub else line
    runs = split_line(t)
    s = {'text': line, 'sub': sub}
    if runs and runs[0][0] == 'hy':
        hy = runs[0][1]
        # head (+ grammar) : definition — collocations
        head, _, rest = hy.partition('։')
        if not _:
            head, rest = hy, ''
        g = [GRAM[x] for x in re.findall(r'(?<!\S)(ա\.|գոյ\.|գ\.|մ\.|ն\.|չ\.)', head)]
        if g:
            s['gram'] = g
        if sub:
            s['phrase'] = head.split(',')[0].strip()
        defn, dash, coll = rest.partition('—')
        defn = defn.strip(' ։.')
        if defn:
            s['def'] = defn
        if dash and coll.strip(' ։.'):
            s['coll'] = [c.strip(' ։.') for c in coll.split(',') if c.strip(' ։.')]
        runs = runs[1:]
    if runs and runs[0][0] == 'it':
        s['it'] = runs[0][1].rstrip('.')
        runs = runs[1:]
    ex = []
    while runs:
        if runs[0][0] == 'hy':
            a = runs[0][1].strip(' ։.')
            it = runs[1][1].rstrip('.') if len(runs) > 1 and runs[1][0] == 'it' else ''
            ex.append({'hy': a, 'it': it})
            runs = runs[2:] if it else runs[1:]
        else:
            ex.append({'hy': '', 'it': runs[0][1]})
            runs = runs[1:]
    if ex:
        s['ex'] = ex
    return s


def app_entries(bs):
    E = []
    for b in bs:
        txt = '\n'.join(b['lines'])
        txt = re.sub(r'\(\?\)', '⟨?⟩', txt)
        p0 = b['page'] - 1 if 'cont' in b['flags'] else b['page']
        p1 = b['page'] + 1 if 'cont-next' in b['flags'] else b['page']
        pg = 'p. %d' % p0 + ('–%d' % p1 if p1 != p0 else '')
        E.append([b['hw'].rstrip('²³'), txt + '\n\n\x0b' + pg + '\x0c\x12' + scanref(b) + '\x13', None, {}])
    return E


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"')
    return '"%s"%s' % (s, '@' + lang if lang else '')


def iri(*p):
    return '<' + BASE + '/' + '/'.join(re.sub(r'[\s/]+', '_', x) for x in p) + '>'


def rdf(structs):
    out = ['@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .',
           '@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .',
           '@prefix lime: <http://www.w3.org/ns/lemon/lime#> .',
           '@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .',
           '@prefix skos: <http://www.w3.org/2004/02/skos/core#> .',
           '@prefix dct: <http://purl.org/dc/terms/> .',
           '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .',
           '@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .',
           '@prefix ciak: <' + BASE + '/vocab#> .', '']
    ids = [iri('e', e['id']) for e in structs]
    out.append('<%s> a lime:Lexicon ;\n  lime:language "xcl" ;\n  dct:title "Dizionario armeno-italiano / Բառգիրք ի բարբառ հայ եւ իտալական" ;\n'
               '  dct:creator "Emmanuele Ciakciak (Մանուէլ Ջախջախեան)" ;\n  dct:publisher "Tipografia di S. Lazzaro, Venezia 1837" ;\n'
               '  dct:source "OCR LexEikôn" ;\n%s .\n' % (BASE, ' ;\n'.join('  lime:entry ' + i for i in ids)))
    POS = {'ածական': 'adjective', 'գոյական': 'noun', 'մակբայ': 'adverb'}
    for e in structs:
        me = iri('e', e['id'])
        t = [me + ' a ontolex:LexicalEntry ;', '  rdfs:label ' + lit(e['hw'], 'xcl') + ' ;',
             '  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep ' + lit(e['hw'], 'xcl') + ' ] ;']
        pos = {POS[g] for s in e['senses'] for g in s.get('gram', []) if g in POS and not s['sub']}
        for p in sorted(pos):
            t.append('  lexinfo:partOfSpeech lexinfo:' + p + ' ;')
        t.append('  ciak:page %d ;' % e['page'])
        for sc in e['scan']:
            t.append('  ciak:scan <%s> ;' % sc)
        for i, s in enumerate(e['senses']):
            t.append('  ontolex:sense ' + iri('e', e['id'], 's%d' % (i + 1)) + ' ;')
        t[-1] = t[-1][:-2] + ' .'
        out.append('\n'.join(t))
        for i, s in enumerate(e['senses']):
            ms = iri('e', e['id'], 's%d' % (i + 1))
            t = [ms + ' a ontolex:LexicalSense ;']
            if s.get('phrase'):
                t.append('  ciak:phrase ' + lit(s['phrase'], 'xcl') + ' ;')
            for g in s.get('gram', []):
                t.append('  ciak:grammar ' + lit(g, 'hy') + ' ;')
            if s.get('def'):
                t.append('  skos:definition ' + lit(s['def'], 'xcl') + ' ;')
            if s.get('it'):
                t.append('  skos:definition ' + lit(s['it'], 'it') + ' ;')
            for c in s.get('coll', []):
                t.append('  ciak:collocation ' + lit(c, 'xcl') + ' ;')
            for x in s.get('ex', []):
                parts = []
                if x['hy']:
                    parts.append('rdf:value ' + lit(x['hy'], 'xcl'))
                if x['it']:
                    parts.append('ciak:translation ' + lit(x['it'], 'it'))
                t.append('  lexicog:usageExample [ a lexicog:UsageExample ; ' + ' ; '.join(parts) + ' ] ;')
            t.append('  ciak:sourceText ' + lit(s['text'], 'xcl') + ' .')
            out.append('\n'.join(t))
    return '\n\n'.join(out) + '\n'


def main():
    bs = list(blocks())
    E = app_entries(bs)
    json.dump({'id': 'b-ciak', 'name': 'Ciakciak, Dizionario armeno-italiano (1837)', 'lang': 'hy', 'entries': E},
              open(os.path.join(ROOT, 'data', 'ciak.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    S, seen = [], {}
    for b in bs:
        hw = b['hw']
        n = seen[hw] = seen.get(hw, 0) + 1
        sid = hw.rstrip('²³') + ('_%d' % n if n > 1 or hw[-1] in '²³' else '')
        S.append({'id': sid, 'hw': hw.rstrip('²³'), 'page': b['page'],
                  'scan': ['%s/q%04d.webp#xywh=%d,%d,%d,%d' % (SCAN, b['page'], COLX[c][0], y0, COLX[c][1] - COLX[c][0], y1 - y0)
                           for c, y0, y1 in b['segs']],
                  'senses': [sense_of(l, hw) for l in b['lines']]})
    json.dump({'source': 'Ciakciak 1837', 'entries': S}, open(os.path.join(ROOT, 'data', 'ciak-struct.json'), 'w'),
              ensure_ascii=False, indent=0)
    open(os.path.join(ROOT, 'data', 'lod', 'ciak.ttl'), 'w').write(rdf(S))
    print(len(E), 'entries;', sum(len(s['senses']) for s in S), 'senses')


if __name__ == '__main__':
    main()
