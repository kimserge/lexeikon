"""Shilakadze 1975 (b-shil): published sample only (tools/shil/sample.txt, p. 263, the first page
of the glossary). The full glossary is internal (copyright: Tbilisi University Press) and is not in
this repository.  -> data/shil.json, data/lod/shil.ttl
usage: python3 tools/shil/build.py"""
import json, os, re, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'brk'))
from rdf import lit, close
SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/shil'
PAGE = 263
IVERIELI = 'https://dspace.nplg.gov.ge/handle/1234/372064'


def card(hw, t):
    t = re.sub(r'იხ\.\s+(\S+)', r'იხ. ↗ \1', t)
    t = re.sub(r'\((\d+(?:;\s*\d+)*)\)$', lambda m: '\x0b§ ' + m.group(1) + '\x0c', t)   # grammar paragraphs
    return hw + '\n' + t + '\n\n\x0bp. %d\x0c' % PAGE


def main():
    rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'tools', 'shil', 'sample.txt'), encoding='utf-8')
            if l.strip() and not l.startswith('#')]
    ents = [[hw, card(hw, t)] for hw, t in rows]
    json.dump(dict(id='b-shil', name='Шилакадзе, Древнеармянско-грузинский словарь (1975), выборка', lang='hy', entries=ents),
              open(os.path.join(ROOT, 'data', 'shil.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    pfx = ('@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .\n@prefix lime: <http://www.w3.org/ns/lemon/lime#> .\n'
           '@prefix skos: <http://www.w3.org/2004/02/skos/core#> .\n@prefix dct: <http://purl.org/dc/terms/> .\n'
           '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n\n')
    out, ids, seen = [], [], {}
    for hw, t in rows:
        k = re.sub(r'[^\w\u0531-\u0587]', '', hw); seen[k] = seen.get(k, 0) + 1
        if seen[k] > 1: k += '-%d' % seen[k]
        ids.append(k); E = f'<{BASE}/e/{k}>'
        ref = re.search(r'იხ\.\s+(\S+)', t)
        gl = re.sub(r'^.*?(?=[\u10D0-\u10FF])', '', t) if not ref else ''
        tt = [f'{E} a ontolex:LexicalEntry ;', f'  rdfs:label {lit(hw, "xcl")} ;',
              f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(hw, "xcl")} ] ;',
              f'  dct:bibliographicCitation {lit("Шилакадзе 1975, с. %d" % PAGE)} ;']
        if gl: tt.append(f'  ontolex:sense [ a ontolex:LexicalSense ; skos:definition {lit(gl.strip(), "ka")} ] ;')
        if ref: tt.append(f'  rdfs:seeAlso <{BASE}/e/{re.sub(r"[^\\w\\u0531-\\u0587]", "", ref.group(1))}> ;')
        out.append(close(tt))
    head = [f'<{BASE}> a lime:Lexicon ;', '  lime:language "xcl" ;',
            '  dct:language <http://lexvo.org/id/iso639-3/xcl> , <http://lexvo.org/id/iso639-3/kat> ;',
            '  dct:title "ძველი სომხური ენის გრამატიკა ქრესტომათიითა და ლექსიკონით: ლექსიკონი (выборка, с. 263)" ;',
            '  dct:creator "ი. შილაკაძე (I. Shilakadze)" ;', '  dct:publisher "Тбилиси: Издательство Тбилисского университета, 1975" ;',
            '  dct:rights "© Издательство Тбилисского университета. Выборка (первая страница словаря); полный текст не публикуется." ;',
            f'  dct:source <{IVERIELI}> ;', f'  lime:lexicalEntries {len(rows)} ;'] + [f'  lime:entry <{BASE}/e/{k}> ;' for k in ids]
    open(os.path.join(ROOT, 'data', 'lod', 'shil.ttl'), 'w', encoding='utf-8').write(pfx + close(head) + '\n' + '\n'.join(out))
    print(len(ents), 'entries')


if __name__ == '__main__':
    main()
