#!/usr/bin/env python3
"""Brockelmann, Lexicon Syriacum (b-brk): build cards from page sources (tools/brk/src/pNNN.txt),
merge them into data/brk.json and the structured model data/brk-struct.json (input of
tools/brk/rdf.py). Cards follow Künzle / Tchoubinof as Payne Smith does (tools/brk/RULES.md).

Source format (blocks separated by blank lines; '#' = comment):
  = <headword> | <page or page–page>      homonymous roots of the book (I, II, III): 1.ܫܥܠ, 2.ܫܘܥܠܐ …
  H <header>            headword with its forms when the book gives them (_pl._ ܫܢ̈ܢܬܐ); default: headword
  P <labels>            gender / part of speech / state (_m._ et _f._, _adi._, _pl._)
  V <class>             vowel class of the imperfect (a, e, o)
  E <(…)>               the book's parenthesis after the headword: etymology, cognates, grammar (N § 87)
  G <text>              sense with its loci; numbered senses one per line (1. … / 2. …)
  G#<stem> <text>       verbal stem opening a new sense (Pa., Etpa., Af., Ettaf. …)
  N <text>              note of the book: (cont. p. 791), (… leg. …) references
  S <scan>              scan fragments: page:x0,y0,x1,y1;… (thousandths of the page width; data/brk-scan/bNNNN.webp)

usage: build.py [-n] [src/p791.txt …]   (no files: all of tools/brk/src; -n: dry run)
"""
import json, re, sys, os, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data')
SYW = r'[ܐ-ݏ̀-ͯـ‌‍]+'
SY = re.compile(SYW)
GENDER = {'m.': 'masculine', 'f.': 'feminine', 'c.': 'commonGender'}
POS = {'adi.': 'adjective', 'adj.': 'adjective', 'adv.': 'adverb', 'n.': 'noun', 'interj.': 'interjection',
       'praep.': 'preposition', 'conj.': 'conjunction', 'pron.': 'pronoun'}
LINEA = str.maketrans({'݈': '̱', '݇': '̄'})   # linea occultans: straight line
LOCUS = re.compile(r'(?:\d+[a-d]?)?(?:[₀-₉]+(?:\.[₀-₉]+)*|u|pu|apu)(?=[\s,;.)]|$)')
ABBR = {'cf', 'ib', 'id', 'etc', 'l', 's', 'v', 'q', 'sq', 'pass', 'al', 'n', 'p', 'cod', 'leg', 'ar', 'h', 'gr', 'pers',
        'acc', 'md', 'jar', 'syr', 'nest', 'jac', 'abs', 'pl', 'f', 'm', 'adi', 'adv', 'met', 'tr', 'intr', 'st', 'cstr',
        'gl', 'metr', 'ult', 'ss', 'cogn', 'chr', 'pal', 'sec', 'u', 'pu', 'apu', 'Hex', 'exc', 'Sab', 'Aeth'}


def parse(path):
    blocks, cur = [], None
    for ln in (l.translate(LINEA) for l in open(path, encoding='utf-8')):
        ln = ln.rstrip('\n')
        if not ln.strip() or ln.startswith('#'):
            continue
        tag, _, rest = ln.partition(' ')
        if tag == '=':
            hw, _, pg = rest.partition('|')
            a, _, b = pg.strip().partition('–')
            cur = {'hw': hw.strip(), 'page': [int(a), int(b or a)], 'lines': []}
            blocks.append(cur)
        else:
            cur['lines'].append((tag, rest))
    return blocks


def mark(s):
    return re.sub(r'_([^_]+)_', '\x02\\1\x03', s)


def plain(s):
    return re.sub(r'_([^_]+)_', r'\1', s)


def nodot(t):
    """No sentence-final period, ; or , (the card is a list of lines, as Künzle / Tchoubinof);
    an abbreviation (ib., l. l., s. l., cf.) keeps its period."""
    t = t.rstrip()
    if t.endswith(('…', '..')):
        return t
    if t[-1:] in ';,':
        return t[:-1].rstrip()
    if not t.endswith('.'):
        return t
    w = re.sub(r'[\x02-\x1f]', '', t[:-1]).split()
    w = (w[-1] if w else '').lstrip('(')
    if w.rstrip('.') in ABBR or re.fullmatch(r'(?:[a-z]\.)+[a-z]?', w) or re.fullmatch(r'[a-z]', w):
        return t
    return t[:-1]


def loci(s):
    """'Gn 27₁₁ (חָלָק), cf. Philox 97₁₀' -> ['Gn 27₁₁', 'Philox 97₁₀'] (source abbreviation + place)"""
    out = []
    for m in re.finditer(r'((?:[A-ZÄÖÜŠψ0-9][\wÄÖÜäöüšŠ²ψ]*\.?\s?){1,4}?)\s?(\d+[a-d]?(?:[₀-₉]+(?:\.[₀-₉]+)*|u|pu|apu)|\d+[A-F](?![a-z])|\d+[a-d]?[₀-₉]+)', s):
        out.append((m.group(1) + ' ' + m.group(2)).replace('  ', ' ').strip())
    return out


def struct(b):
    e = {'hw': b['hw'], 'lemma': re.sub(r'^\d+\.', '', b['hw']), 'page': b['page'], 'labels': [], 'gender': [],
         'pos': [], 'senses': [], 'notes': [], 'scan': []}
    for tag, rest in b['lines']:
        if tag == 'H':
            e['header'] = plain(rest)
            e['forms'] = [{'syr': w, 'label': l.strip()} for l, w in re.findall(r'_([^_]+)_\s*(' + SYW + ')', rest)]
        elif tag == 'P':
            lb = re.findall(r'_([^_]+)_', rest)
            e['labels'] += lb
            e['gender'] += [GENDER[x] for x in lb if x in GENDER]
            e['pos'] += [POS[x] for x in lb if x in POS]
        elif tag == 'V':
            e['vowelClass'] = rest.strip()
        elif tag == 'E':
            e['etym'] = plain(rest).strip()
        elif tag.startswith('G'):
            stem = tag[2:].replace(' ', ' ') if tag.startswith('G#') else ''
            m = re.match(r'^(\d+)\.\s*', rest)
            if stem or not e['senses'] or m:
                base = e['senses'][-1]['stem'] if e['senses'] and not stem else stem
                e['senses'].append({'n': (m.group(1) if m else '0'), 'stem': base or '', 'def': '', 'loci': []})
            s = e['senses'][-1]
            txt = plain(rest[m.end():] if m else rest).strip()
            s['def'] = nodot((s['def'] + ' ' + txt).strip())
            s['loci'] += loci(txt)
        elif tag == 'N':
            e['notes'].append(plain(rest))
        elif tag == 'S':
            e['scan'] = [x for x in rest.split(';') if x]
    if not e['pos'] and e['gender']:
        e['pos'] = ['noun']
    return e


def card(b):
    """header; labels chip (+ vowel class) and the book's parenthesis in grey; senses (stem as a chip at
    the line start); notes in grey; blank line; page + scan."""
    hw = re.sub(r'^\d+\.', '', b['hw'])
    head = [mark(r) for t, r in b['lines'] if t == 'H'] or [hw]
    out = [head[0]]
    P = ' '.join(mark(r) for t, r in b['lines'] if t == 'P')
    V = ' '.join('\x02' + r.strip() + '\x03' for t, r in b['lines'] if t == 'V')
    E = ' '.join(r.strip() for t, r in b['lines'] if t == 'E')
    lab = ' '.join(x for x in [P, V] if x)
    if lab or E:
        out.append(' '.join(x for x in [lab, ('\x0e' + mark(E) + '\x0f') if E else ''] if x))
    for t, r in b['lines']:
        if t.startswith('G'):
            stem = t[2:].replace(' ', ' ') if t.startswith('G#') else ''
            out.append(('\x02' + stem + '\x03 ' if stem else '') + nodot(mark(r)))
        elif t == 'N':
            out.append('\x0e' + mark(r.strip()) + '\x0f')
    a, c = b['page']
    sc = ';'.join(r for t, r in b['lines'] if t == 'S')
    out += ['', '\x0bp. ' + (str(a) if a == c else f'{a}–{c}') + '\x0c' + (f'\x12{sc}\x13' if sc else '')]
    return '\n'.join(out)


def main(argv):
    dry = '-n' in argv
    files = [a for a in argv if a != '-n'] or sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt')))
    blocks = [b for f in files for b in parse(f)]
    entries = [[re.sub(r'^\d+\.', '', b['hw']), card(b)] for b in blocks]
    model = [struct(b) for b in blocks]
    if dry:
        for x in entries:
            print('────', x[0]); print(re.sub(r'[\x02\x03\x0e\x0f]', '', x[1]).replace('\x0b', '‹').replace('\x0c', '›').split('\x12')[0])
        return
    jp, sp = os.path.join(DATA, 'brk.json'), os.path.join(DATA, 'brk-struct.json')
    D = json.load(open(jp, encoding='utf-8'))
    S = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else []
    new = {(e['hw'], tuple(e['page'])) for e in model}
    if S and len(files) < len(glob.glob(os.path.join(HERE, 'src', 'p*.txt'))):
        keep = [i for i, s in enumerate(S) if (s['hw'], tuple(s['page'])) not in new]
        D['entries'] = [D['entries'][i] for i in keep] + entries
        S = [S[i] for i in keep] + model
    else:
        D['entries'], S = entries, model
    order = sorted(range(len(S)), key=lambda i: (S[i]['page'][0], i))
    D['entries'] = [D['entries'][i] for i in order]
    S = [S[i] for i in order]
    json.dump(D, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(S, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(entries)} entries -> data/brk.json ({len(D["entries"])} total), data/brk-struct.json')


if __name__ == '__main__':
    main(sys.argv[1:])
