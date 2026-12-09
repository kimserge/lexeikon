#!/usr/bin/env python3
"""ՆԲՀԼ (b-nbhl) -> OntoLex-Lemon RDF (Turtle), as tools/ciak and tools/graf (core + lexinfo + lime + lexicog).

usage: python3 tools/nbhl/rdf.py DSL OUTDIR        -> OUTDIR/nbhl.ttl (all entries; private, see build.py)
       python3 tools/nbhl/rdf.py --meta            -> data/lod/nbhl.ttl (lexicon description only; public)

Model
  lime:Lexicon <…/nbhl>                    lime:language "xcl"; definitions in Classical Armenian (@xcl)
  ontolex:LexicalEntry <…/nbhl/e/{key}>    key = headword (homonyms of the DSL «ՀԱՐԿ 2» and blocks I., II. of a card:
                                           {key}-2, -3 …); canonicalForm @xcl; nbhl:homonym "II."
  nbhl:declension                          the endings printed after the headword «(ի, աւ, աց, օք.)»
  nbhl:dating                              «Chronological Sequence» of the DSL (Early classical, 5c, 10c …)
  lexinfo:partOfSpeech                     ա. adjective, գ. noun, ն. transitive verb, չ. intransitive verb (as verb +
                                           nbhl:voice), մ. adverb, մջ. interjection, ըն. participle
  ontolex:sense <…/s{i}>                   one per definition line: skos:definition @xcl (Greek and Latin glosses
                                           of the book stay inside the text), nbhl:posLabel as printed
  lexicog:usageExample                     the quotations «*…» following a definition (rdf:value @xcl; the source
                                           abbreviation of the book stays at its end)
  rdfs:seeAlso                             Տ. / Տե՛ս WORD -> <…/nbhl/e/WORD>
  dct:bibliographicCitation                «ՆԲՀԼ I, էջ 637»; nbhl:volume, nbhl:page
"""
import os, re, sys, json, collections
sys.path.insert(0, os.path.dirname(__file__))
import build

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/nbhl'
V = BASE + '/vocab#'
PFX = """@prefix ontolex: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix lexinfo: <http://www.lexinfo.net/ontology/3.0/lexinfo#> .
@prefix lime: <http://www.w3.org/ns/lemon/lime#> .
@prefix lexicog: <http://www.w3.org/ns/lemon/lexicog#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dct: <http://purl.org/dc/terms/> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix nbhl: <""" + V + """> .

"""
POSMAP = {'ա.': 'lexinfo:adjective', 'գ.': 'lexinfo:noun', 'ն.': 'lexinfo:verb', 'չ.': 'lexinfo:verb',
          'մ.': 'lexinfo:adverb', 'մջ.': 'lexinfo:interjection', 'ըն.': 'lexinfo:participle', 'ած.': 'lexinfo:adjective',
          'նխ.': 'lexinfo:preposition'}


def lit(s, lang=None):
    s = s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ')
    return '"' + s + '"' + ('@' + lang if lang else '')


def iri(k):
    return '<' + BASE + '/e/' + re.sub(r'[\s<>"{}|^`\\]', '_', k) + '>'


def lexicon(keys, n):
    t = [f'<{BASE}> a lime:Lexicon ;', '  lime:language "xcl" ;',
         '  dct:language <http://lexvo.org/id/iso639-3/xcl> ;',
         '  dct:title "Նոր բառգիրք հայկազեան լեզուի"@xcl , "Nor Baṙgirkʻ Haykazean Lezui (New Dictionary of the Armenian Language)"@en ;',
         '  dct:creator "Գաբրիէլ Աւետիքեան" , "Խաչատուր Սիւրմէլեան" , "Մկրտիչ Աւգերեան" ;',
         '  dct:publisher "Venice, S. Lazzaro, 1836 (vol. I), 1837 (vol. II)" ;',
         '  dct:source "ABBYY Lingvo DSL «Nor Bargirk (Hy-Hy)» v1.0, Promemo 2007" ;',
         '  dct:accessRights "LexEikôn: available to signed-in users" ;',
         f'  lime:lexicalEntries {n} ;']
    t += [f'  lime:entry {iri(k)} ;' for k in keys]
    t[-1] = t[-1][:-2] + ' .'
    return '\n'.join(t)


def main(src, outdir):
    C = build.cards(build.read(src))
    seen = collections.Counter()
    out, keys = [], []
    for h, body in C:
        hw, hom, text, blocks = build.convert(h, body)
        for bi, B in enumerate(blocks):
            seen[hw] += 1
            k = hw if seen[hw] == 1 else f'{hw}-{seen[hw]}'
            keys.append(k)
            E = iri(k)
            t = [f'{E} a ontolex:LexicalEntry ;', f'  rdfs:label {lit(hw, "xcl")} ;',
                 f'  ontolex:canonicalForm [ a ontolex:Form ; ontolex:writtenRep {lit(hw, "xcl")} ] ;']
            if B['num']:
                t.append(f'  nbhl:homonym {lit(B["num"])} ;')
            if B['gram']:
                t.append(f'  nbhl:declension {lit(B["gram"], "xcl")} ;')
            if B['date']:
                t.append(f'  nbhl:dating {lit(B["date"])} ;')
            pos = []
            for p, _ in B['defs']:
                for lab in re.findall(r'մջ\.|ած\.|ըն\.|նխ\.|[ագնչմ]\.', p):
                    if POSMAP.get(lab) and POSMAP[lab] not in pos:
                        pos.append(POSMAP[lab])
            for p in pos:
                t.append(f'  lexinfo:partOfSpeech {p} ;')
            refs = []
            for k2, v in B['items']:
                s = v if k2 == 'x' else v[1]
                refs += re.findall(r'(?:Տ\.|Տե՛ս)\s+(?:եւ\s+|զ)?([' + build.CAPS + r'][' + build.CAPS + r'՛]+)', s)
            for r in dict.fromkeys(refs):
                if r != hw:
                    t.append(f'  rdfs:seeAlso {iri(r)} ;')
            if B['ref']:
                v, p = B['ref']
                t += [f'  dct:bibliographicCitation {lit("ՆԲՀԼ " + v + ", էջ " + str(p))} ;',
                      f'  nbhl:volume {1 if v == "I" else 2} ;', f'  nbhl:page {p} ;']
            senses, cur = [], None
            for k2, v in B['items']:
                if k2 == 'd':
                    cur = [v, []]
                    senses.append(cur)
                elif cur is None:
                    cur = [('', ''), [v]]
                    senses.append(cur)
                else:
                    cur[1].append(v)
            S = []
            for i, ((p, d), exs) in enumerate(senses, 1):
                SI = f'<{BASE}/e/{re.sub(r"[ <>]", "_", k)}/s{i}>'
                t.append(f'  ontolex:sense {SI} ;')
                s = [f'{SI} a ontolex:LexicalSense ;']
                if d:
                    s.append(f'  skos:definition {lit(d, "xcl")} ;')
                if p:
                    s.append(f'  nbhl:posLabel {lit(p, "xcl")} ;')
                for x in exs:
                    s.append(f'  lexicog:usageExample [ a lexicog:UsageExample ; rdf:value {lit(x, "xcl")} ] ;')
                s[-1] = s[-1][:-2] + ' .'
                S.append('\n'.join(s))
            t[-1] = t[-1][:-2] + ' .'
            out.append('\n'.join(t) + ('\n\n' + '\n\n'.join(S) if S else ''))
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, 'nbhl.ttl'), 'w') as f:
        f.write(PFX + lexicon(keys, len(keys)) + '\n\n' + '\n\n'.join(out) + '\n')
    print(len(keys), 'lexical entries')


def meta():
    voc = f"""<{BASE}> a lime:Lexicon ;
  lime:language "xcl" ;
  dct:language <http://lexvo.org/id/iso639-3/xcl> ;
  dct:title "Նոր բառգիրք հայկազեան լեզուի"@xcl , "Nor Baṙgirkʻ Haykazean Lezui (New Dictionary of the Armenian Language)"@en ;
  dct:creator "Գաբրիէլ Աւետիքեան" , "Խաչատուր Սիւրմէլեան" , "Մկրտիչ Աւգերեան" ;
  dct:publisher "Venice, S. Lazzaro, 1836 (vol. I), 1837 (vol. II)" ;
  dct:source "ABBYY Lingvo DSL «Nor Bargirk (Hy-Hy)» v1.0, Promemo 2007" ;
  lime:lexicalEntries 54694 ;
  dct:accessRights "The entries (OntoLex: LexicalEntry, LexicalSense, lexicog:UsageExample) are available to signed-in LexEikôn users: https://lexeikon-projects.revsergeykim.workers.dev/priv/nbhl.ttl (Authorization: Bearer <token>)" .
"""
    open(os.path.join(ROOT, 'data', 'lod', 'nbhl.ttl'), 'w').write(PFX + voc)


if __name__ == '__main__':
    if sys.argv[1:] == ['--meta']:
        meta()
    else:
        main(sys.argv[1], sys.argv[2])
