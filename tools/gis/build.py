#!/usr/bin/env python3
"""Gismondi, Glossarium (b-gis): build cards from page sources (tools/gis/src/pNNN.txt),
merge them into data/gis.json and the structured model data/gis-struct.json
(input of tools/gis/rdf.py), and print a proofreading report.

Cards follow the Tchoubinof model (tools/tch/RULES.md) adapted to a Syriac–Latin glossary,
see tools/gis/RULES.md.

Source format (blocks separated by blank lines; '#' = comment):
  = <headword> | <page or page–page>   headword = consonantal skeleton of the first word;
                                        homonyms numbered by LexEikôn: 1.ܐܓܪ, 2.ܐܓܪ
  H <header>            the Syriac words opening the line, as printed (vowels of the book only);
                        labels in _…_ (_pl._, _vel_, _et_, _it._, _pro_ …)
  G <gloss>             Latin gloss; may contain _labels_ and Syriac (forms of the book)
  G#<stem> <text>       verbal stem opening a new sense, as printed in the line: G#Ethpe. ܐܶܬܬܚܶܕ …
  X <Syriac> | <Latin>  phrase of the book with its translation (under the last G)
  R <ref>               cross reference of the book (_vide_ ↗ X); bottom of the card
  S <scan>              scan fragments page:x0,y0,x1,y1;… (thousandths of the page width; data/gis-scan/gNNNN.webp)
  S inline              entry printed inside the preceding one (no own fragment)
Doubtful reading: (?Lê) right after the word, kept in the card text (the app shows «Lê» as a red superscript).

usage: build.py [-n] [src/p003.txt …]   (no files: all of tools/gis/src; -n: dry run)
Proofreading (internal, optional): SYR_REF=/path/ref.py points to a checker kept outside the repository.
"""
import json, re, sys, os, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data')
SYW = r'[ܐ-ݏ̀-ͯ]+'
SY = re.compile(SYW)
STEMS = ('Pe.', 'Peal', 'Pa.', 'Aph.', 'Ethpe.', 'Ethpa.', 'Ettaph.', 'Shaph.', 'Eshtaph.', 'Palp.', 'Ethpalp.', 'Pali.', 'Ethpali.')
POS = {'adj.': 'adjective', 'adv.': 'adverb', 'interj.': 'interjection', 'conj.': 'conjunction', 'praep.': 'preposition',
       'pron.': 'pronoun', 'subst.': 'noun', 'n. pr.': 'properNoun', 'part.': 'participle', 'verb. denom.': 'verb'}
GENDER = {'m.': 'masculine', 'f.': 'feminine', 'masc.': 'masculine', 'fem.': 'feminine', 'c.': 'commonGender'}
DOUBT = '(?Lê)'
LINEA = str.maketrans({'݈': '̱', '݇': '̄'})


def parse(path):
    blocks, cur = [], None
    for ln in open(path, encoding='utf-8'):
        ln = ln.rstrip('\n').translate(LINEA)
        if not ln.strip() or ln.startswith('#'):
            continue
        tag, _, rest = ln.partition(' ')
        if tag == '=':
            hw, _, pg = rest.partition('|')
            a, _, b = pg.strip().partition('–')
            cur = {'hw': hw.strip(), 'page': [int(a), int(b or a)], 'lines': []}
            blocks.append(cur)
        else:
            cur['lines'].append((tag, rest.strip()))
    return blocks


def labels(s):
    return [m.strip() for m in re.findall(r'_([^_]+)_', s)]


def mark(s):
    s = re.sub(r'_([^_]+)_', '\x02\\1\x03', s)
    return s.replace(DOUBT, '')          # app: red «?Lê»


def plain(s):
    return re.sub(r'_([^_]+)_', r'\1', s).replace(DOUBT, '').replace('↗ ', '').strip()


def cons(w):
    return ''.join(c for c in w if 'ܐ' <= c <= 'ܯ')


def syr_words(s):
    return [w for w in SY.findall(s.replace(DOUBT, '')) if cons(w)]


def header_forms(h):
    """'ܐܰܒ, ܐܰܒܳܐ; _pl._ ܐܰܒܳܗ̈ܶܐ _vel_ …' -> [{'syr', 'label'}] (label = the last grammatical label before it)"""
    out, lab = [], ''
    for tok in re.finditer(r'_([^_]+)_|(' + SYW + r')(\(\?Lê\))?|—', h):
        if tok.group(1):
            t = tok.group(1).strip()
            if t not in ('vel', 'et', 'seu', 'it.', 'pro', 'sive'):
                lab = t
            elif t == 'pro':
                lab = 'pro'
        elif tok.group(0) == '—':
            out and out[-1].update(root=True)
        elif cons(tok.group(2)):
            out.append({'syr': tok.group(2), 'label': lab, 'doubt': bool(tok.group(3))})
            if lab == 'pro':
                lab = ''
    return out


SCAN = {}
for _f in sorted(glob.glob(os.path.join(HERE, 'scan', 'g*.json'))):
    for _k, _v in json.load(open(_f, encoding='utf-8')).items():
        SCAN.setdefault(_k, []).extend(_v)


def scan_of(b):
    own = [r for t, r in b['lines'] if t == 'S' and r != 'inline']
    if own:
        return [x for r in own for x in r.split(';')]
    return SCAN.get(f"{b['hw']}|{b['page'][0]}", [])


def struct(b):
    hw = re.sub(r'^\d+\.', '', b['hw'])
    e = {'hw': b['hw'], 'n': int(b['hw'].split('.')[0]) if re.match(r'^\d+\.', b['hw']) else 0,
         'page': b['page'], 'header': '', 'forms': [], 'senses': [], 'xrefs': [], 'scan': scan_of(b),
         'labels': [], 'pos': [], 'gender': []}
    for tag, rest in b['lines']:
        if tag == 'H':
            e['header'] = plain(rest)
            e['forms'] = header_forms(rest)
            e['labels'] += labels(rest)
        elif tag == 'G' or tag.startswith('G#'):
            stem = tag[2:].replace(' ', ' ') if tag.startswith('G#') else ''
            lb = labels(rest)
            e['labels'] += lb
            body = rest
            fm = re.match(r'^((?:' + SYW + r'(?:\(\?Lê\))?\s*(?:_[^_]+_\s*)?,?\s*)+)', rest) if stem else None
            form = fm.group(1).strip(' ,') if fm else ''
            if fm:
                body = rest[fm.end():]
            e['senses'].append({'n': str(len(e['senses'])), 'stem': stem, 'form': plain(form),
                                'def': plain(re.sub(r'_[^_]+_', lambda m: m.group(0) if m.group(0)[1:-1] in ('mosaica i. e.',) else m.group(0), body)).strip(' .;:,'),
                                'labels': lb, 'ex': [], 'syr': syr_words(body)})
        elif tag == 'X':
            syr, _, la = rest.partition(' | ')
            if not e['senses']:
                e['senses'].append({'n': '0', 'stem': '', 'form': '', 'def': '', 'labels': [], 'ex': [], 'syr': []})
            e['senses'][-1]['ex'].append({'syr': plain(syr), 'la': plain(la)})
        elif tag == 'R':
            e['xrefs'] += [plain(x) for x in re.split(r'[,;]', re.sub(r'_[^_]+_', '', rest)) if cons(x)]
    e['pos'] = sorted({POS[x] for x in e['labels'] if x in POS})
    e['gender'] = sorted({GENDER[x] for x in e['labels'] if x in GENDER})
    lem = next((f['syr'] for f in e['forms'] if f['label'] not in ('pro',) and not f.get('root')), None)
    e['lemma'] = lem or (e['forms'][0]['syr'] if e['forms'] else hw)
    e['doubt'] = any(DOUBT in r for _, r in b['lines'])
    return e


def card(b):
    """Lines: header; Latin gloss(es); stems as new lines with a chip; ⁣phrase ‘translation’; ↗; page + scan."""
    out = []
    for tag, rest in b['lines']:
        if tag == 'H':
            out.append(mark(rest))
        elif tag == 'G':
            out.append(mark(re.sub(r'\.$', '', rest)))
        elif tag.startswith('G#'):
            out.append('\x02' + tag[2:].replace(' ', ' ') + '\x03 ' + mark(re.sub(r'\.$', '', rest)))
        elif tag == 'X':
            syr, _, la = rest.partition(' | ')
            out.append('⁣' + mark(syr.strip()) + (f' ‘{mark(la.strip())}’' if la.strip() else ''))
    out += [mark(r) for t, r in b['lines'] if t == 'R']
    a, c = b['page']
    sc = ';'.join(scan_of(b))
    out += ['', '\x0bp. ' + (str(a) if a == c else f'{a}–{c}') + '\x0c' + (f'\x12{sc}\x13' if sc else '')]
    return '\n'.join(out)


def check(e, R):
    """report line: headword known to SEDRA / vowels; unknown Syriac words with near skeletons"""
    words = [f['syr'] for f in e['forms']] + [w for s in e['senses'] for w in s['syr'] + syr_words(s['form'])] \
        + [w for s in e['senses'] for x in s['ex'] for w in syr_words(x['syr'])]
    out = []
    for w in dict.fromkeys(words):
        st, voc = R.vowels(w)
        if st == 'match':
            continue
        if not R.known(w):
            nr = R.near(w)[:3]
            out.append(f'? {w}' + (f'≈{"/".join(nr)}' if nr else ''))
        elif st in ('differ',) and re.search('[ܰܳܶܺܽ]', w):
            out.append(f'≠ {w}:{"/".join(voc[:3])}')
    return out


def main(argv):
    dry = '-n' in argv
    files = [a for a in argv if a != '-n'] or sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt')))
    blocks = [b for f in files for b in parse(f)]
    R = None
    if os.environ.get('SYR_REF'):
        import importlib.util
        sp = importlib.util.spec_from_file_location('ref', os.environ['SYR_REF'])
        ref = importlib.util.module_from_spec(sp); sp.loader.exec_module(ref); R = ref.load()
    entries, model = [], []
    seen = {}
    for b in blocks:
        k = (b['hw'], b['page'][0])
        if k in seen:
            print('duplicate headword on the page:', b['hw'], b['page'][0]); sys.exit(1)
        seen[k] = 1
        e = struct(b)
        entries.append([b['hw'], card(b)])
        model.append(e)
        if R:
            r = check(e, R)
            if r:
                print(f"{b['hw']:<16} p.{b['page'][0]:<3} " + '  '.join(r))
    if dry:
        for x in entries[:int(os.environ.get('SHOW', '0'))]:
            print('────', x[0]); print(x[1].replace('\x02', '‹').replace('\x03', '›').replace('\x0b', '').replace('\x0c', ''))
        print(len(entries), 'entries (dry run)')
        return
    jp, sp = os.path.join(DATA, 'gis.json'), os.path.join(DATA, 'gis-struct.json')
    D = json.load(open(jp, encoding='utf-8')) if os.path.exists(jp) else {
        'id': 'b-gis', 'name': 'Gismondi, Linguae syriacae grammatica et chrestomathia cum glossario: Glossarium', 'lang': 'syr', 'entries': []}
    S = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else []
    new = {tuple(e['page']) and (e['hw'], e['page'][0]) for e in model}
    pages = {e['page'][0] for e in model}
    keep = [i for i, s in enumerate(S) if s['page'][0] not in pages]   # a rebuilt page replaces all of its entries
    D['entries'] = [D['entries'][i] for i in keep] + entries
    S = [S[i] for i in keep] + model
    order = sorted(range(len(S)), key=lambda i: (S[i]['page'][0], i))
    D['entries'] = [D['entries'][i] for i in order]
    S = [S[i] for i in order]
    json.dump(D, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(S, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(entries)} entries -> data/gis.json ({len(D["entries"])} total), data/gis-struct.json')


if __name__ == '__main__':
    main(sys.argv[1:])
