#!/usr/bin/env python3
"""Payne Smith (b-psm): build cards from page sources (tools/psm/src/pNNN.txt),
merge them into data/psm.json and the structured model data/psm-struct.json
(input of tools/psm/rdf.py), and print a proofreading report.

Cards follow the Künzle / Tchoubinof model (tools/kun/RULES.md, tools/tch/RULES.md),
see tools/psm/RULES.md.

Source format (blocks separated by blank lines; '#' = comment):
  = <headword> | <page or page–page>
  H <header>            headword and its forms; a form label in _…_ before its form (_pl._ ܐܡܝܪ̈ܐ)
  P <labels> {{etym}}   gender / part of speech (_m._, _adj._ …), {{ἀήρ}} = etymon (Greek etc.)
  G <gloss>             general gloss (sense 0); may contain _labels_ and Syriac
  G#<stem> <text>       (spaces inside <stem> are NBSP: G#Act. part.) verbal stem or participle opening a new sense: G#Ethpe. ܐܶܫܬܐܶܠ to excuse oneself
  X <Syriac> | <English>   example / phrase with translation (under the last G)
  C with <Syriac> | <English>   construction: the verb or noun with a preposition / object
                        (tools/psm/constructions.py moves them out of the glosses)
  R <ref>               cross reference of the book (rt. ↗ X, see ↗ X, _Derivatives_ ↗ …); bottom of the card
  S <scan>              scan fragments: page:x0,y0,x1,y1;…  (thousandths of the page width; data/psm-scan/pNNNN.webp)

usage: build.py [-n] [src/p001.txt …]   (no files: all of tools/psm/src; -n: dry run)
Proofreading (internal, optional): SYR_REF=/path/ref.py points to a checker kept outside the repository.
"""
import json, re, sys, os, glob, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data')
SYW = r'[ܐ-ݏ̀-ͯـ‌‍]+'
SY = re.compile(SYW)
GENDER = {'m.': 'masculine', 'f.': 'feminine', 'fem.': 'feminine', 'com. gen.': 'commonGender', 'm. and f.': 'commonGender'}
POS = {'adj.': 'adjective', 'adv.': 'adverb', 'interj.': 'interjection', 'subst.': 'noun', 'pr. n.': 'properNoun',
       'part. adj.': 'adjective', 'demonst. pron.': 'demonstrativePronoun', 'interrog.': 'interrogativePronoun',
       'conj.': 'conjunction', 'prep.': 'preposition', 'pron.': 'pronoun', 'numer.': 'numeral', 'num.': 'numeral'}
ETYM = {'Pers.': 'fa', 'Ar.': 'ar', 'Arab.': 'ar', 'Heb.': 'he', 'Germ.': 'de', 'Chald.': 'arc', 'Lat.': 'la',
        'Gr.': 'grc', 'Turk.': 'tr', 'Copt.': 'cop', 'Arm.': 'hy', 'Assyr.': 'akk'}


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


ABBR = {'&c', 'esp', 'i.e', 'e.g', 'syr', 'pers', 'gr', 'heb', 'ar', 'lat', 'pl', 'sing', 'm', 'f', 'part',
        'act', 'pass', 'masc', 'fem', 'emph', 'abs', 'constr', 'adj', 'adv', 'subst', 'prep', 'conj', 'interj',
        'pron', 'n', 'v', 'cf', 'etc', 'viz', 'sc', 'ib', 'id', 'al', 'lit', 'opp', 'trans', 'intr', 'ref', 'rt',
        'eccl', 'med', 'bot', 'gram', 'phil', 'theol', 'astron', 'math', 'chem', 'pr', 'ethpa', 'ethpe', 'pa',
        'pe', 'aph', 'ettaph', 'shaph', 'eshtaph', 'palp', 'ethpalp', 'denom', 'dimin', 'fig', 'metaph'}


def nodot(t):
    """The card is a list of lines (as in Künzle/Chubinov): no sentence-final period. An abbreviation keeps its
    period (&c., esp., pl.); Syriac, Greek, numbers and full English words lose it."""
    if not t.endswith('.') or t.endswith('..'):
        return t
    w = re.sub(r'[\x02-\x1f]', '', t[:-1]).split()
    w = w[-1] if w else ''
    if w.lstrip('(').lower() in ABBR or re.fullmatch(r'[A-Za-z]', w) or re.fullmatch(r'(?:[a-z]\.)+[a-z]', w):
        return t
    return t[:-1]


LINEA = str.maketrans({'\u0748': '\u0331', '\u0747': '\u0304'})   # linea occultans: straight line (below / above)


def mark(s):
    return re.sub(r'_([^_]+)_', '\x02\\1\x03', s)


def plain(s):
    return re.sub(r'_([^_]+)_', r'\1', s)


def labels(s):
    return [m.strip() for m in re.findall(r'_([^_]+)_', s)]


def forms_of(h):
    """'ܐܳܐܰܪ _pl._ ܐܳܐܰܪ̈ܶܣ' -> [{'syr': 'ܐܳܐܰܪ̈ܶܣ', 'label': 'pl.'}] (the headword itself excluded)"""
    out, lab = [], ''
    for m in re.finditer(r'_([^_]+)_|(' + SYW + r')', h):
        if m.group(1):
            lab = m.group(1).strip()
        elif len(m.group(2).strip('̈ ')) > 0:
            out.append({'syr': m.group(2), 'label': lab})
    return out


def struct(b):
    e = {'hw': b['hw'], 'n': int(b['hw'].split('.')[0]) if re.match(r'^\d+\.', b['hw']) else 0, 'page': b['page'], 'senses': [], 'xrefs': [], 'scan': []}
    for tag, rest in b['lines']:
        if tag == 'H':
            e['header'] = plain(rest)
            f = forms_of(rest)
            e['lemma'] = f[0]['syr'] if f else re.sub(r'^\d+\.', '', b['hw'])
            e['forms'] = f[1:]
            # «ܐܒܕܳܢ, ܐܒܕܳܢܳܐ»: absolute and emphatic state of one noun (one card, two citation forms)
            if f and len(f) > 1 and not f[1]['label']:
                a, b2 = f[0]['syr'], f[1]['syr']
                if b2.startswith(a) and SYR.cons(b2[len(a):]) == 'ܐ':
                    e['states'] = {'abs': a, 'emph': b2}
                    f[0]['state'], f[1]['state'] = 'absolute', 'emphatic'
                    e['lemma'], e['forms'] = b2, [dict(f[0], label='abs.')] + f[2:]
        elif tag == 'P':
            lb = labels(rest)
            e['gender'] = [GENDER[x] for x in lb if x in GENDER]
            e['pos'] = [POS[x] for x in lb if x in POS] or (['noun'] if e['gender'] else [])
            e['labels'] = lb
            e['etym'] = [{'lang': ETYM.get(x, ''), 'abbr': x} for x in lb if x in ETYM]
            for g in re.findall(r'\{\{(.*?)\}\}', rest):
                for w in [w.strip() for w in g.split(',') if w.strip()]:
                    e['etym'].append({'lang': 'grc' if re.search(r'[Ͱ-Ͽἀ-῿]', w) else '', 'form': w})
        elif tag.startswith('G'):
            stem = tag[2:].replace('\u00a0', ' ') if tag.startswith('G#') else ''
            if stem or not e['senses']:
                fm = re.match(r'^(' + SYW + r')', rest) if stem else None
                e['senses'].append({'n': stem or '0', 'stem': stem, 'form': fm.group(1) if fm else '',
                                    'def': [], 'labels': [], 'ex': []})
            s = e['senses'][-1]
            s['def'].append(plain(rest[len(s['form']):] if s['form'] and rest.startswith(s['form']) else rest).strip(' ,;'))
            s['labels'] += labels(rest)
        elif tag == 'X':
            syr, _, en = rest.partition(' | ')
            if not e['senses']:
                e['senses'].append({'n': '0', 'stem': '', 'form': '', 'def': [], 'labels': [], 'ex': []})
            e['senses'][-1]['ex'].append({'syr': syr.strip(), 'en': en.strip()})
        elif tag == 'C':
            pat, _, en = rest.partition(' | ')
            if not e['senses']:
                e['senses'].append({'n': '0', 'stem': '', 'form': '', 'def': [], 'labels': [], 'ex': []})
            gov = SY.findall(pat)
            e['senses'][-1].setdefault('cx', []).append({'pattern': plain(pat).strip(), 'governs': gov, 'en': en.strip()})
        elif tag == 'R':
            kind = (labels(rest) or ['see'])[0].rstrip(',')
            e['xrefs'].append({'kind': 'root' if kind == 'rt.' else kind,
                               'targets': [t for t in re.findall(r'↗\s*(' + SYW + ')', rest)] or SY.findall(rest)})
        elif tag == 'S':
            e['scan'] = [x for x in rest.split(';') if x]
    e.setdefault('lemma', re.sub(r'^\d+\.', '', b['hw']))
    return e


def card(b):
    """Card text (Künzle / Tchoubinof order): header; labels chip + etymology; glosses and stems
    (stem label as chip at the line start); U+2063 phrase ‘translation’; ↗ references; page + scan."""
    out = []
    for tag, rest in b['lines']:
        if tag == 'H':
            out.append(mark(rest))
        elif tag == 'P':
            ety = re.findall(r'\{\{(.*?)\}\}', rest)
            lb = re.sub(r'\s*\{\{.*?\}\}', '', rest).strip()
            out.append(' '.join(x for x in [mark(lb), ('\x0e\x10' + ', '.join(ety) + '\x11\x0f') if ety else ''] if x))
        elif tag.startswith('G'):
            stem = tag[2:].replace('\u00a0', ' ') if tag.startswith('G#') else ''
            txt = re.sub(r'^[.;,]\s+', '', mark(rest).rstrip())
            txt = re.sub(r'(?<=[a-z\)])[;,]$', '', txt)          # the card is a list: no trailing ; or ,
            out.append(('\x02' + stem + '\x03 ' if stem else '') + nodot(txt))
        elif tag == 'X':
            syr, _, en = rest.partition(' | ')
            en = nodot(en.strip())
            out.append(f'⁣{syr.strip()} ‘{en.strip()}’' if en else '⁣' + syr.strip())
        elif tag == 'C':                # construction «with ܡܶܢ ‘to be deprived of’»: «with» grey, as a label
            pat, _, en = rest.partition(' | ')
            en = nodot(en.strip())
            pat = re.sub(r'^([Ww]ith)\s+', '_\\1_ ', pat.strip())
            out.append(f'⁣{mark(pat)} ‘{en.strip()}’')
    out += [nodot(mark(rest).rstrip()) for tag, rest in b['lines'] if tag == 'R']
    a, c = b['page']
    sc = ';'.join(x for tag, rest in b['lines'] if tag == 'S' for x in [rest])
    out += ['', '\x0bp. ' + (str(a) if a == c else f'{a}–{c}') + '\x0c' + (f'\x12{sc}\x13' if sc else '')]
    return '\n'.join(out)


# ---------- proofreading: optional internal checker outside the repository (env SYR_REF) ----------
class SYR:
    @staticmethod
    def cons(w):
        return ''.join(c for c in w if '\u0710' <= c <= '\u072f')


def load_ref():
    p = os.environ.get('SYR_REF')
    if not p or not os.path.exists(p):
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location('syr_ref', p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.load()


def check(e, b, R):
    """headword: known to the reference lists? vocalisation status; other Syriac words of the card:
    unknown ones with close known skeletons (≈, * = confusable letters)"""
    lem = e['lemma']
    st, cands = R.vowels(lem)
    words = set()
    for tag, rest in b['lines']:
        if tag in ('H', 'X') or tag.startswith('G'):
            words.update(w for w in SY.findall(rest.split(' | ')[0]) if len(SYR.cons(w)) > 1 and '\u0304' not in w)
    unk = sorted(w for w in words if not R.known(w))
    return {'src': R.source(lem) or R.source(re.sub(r'^\d+\.', '', b['hw'])), 'vow': st, 'cands': cands[:6],
            'unknown': unk, 'near': {w: R.near(w) for w in unk if R.near(w)}}


def main(argv):
    dry = '-n' in argv
    files = [a for a in argv if a != '-n'] or sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt')))
    blocks = [b for f in files for b in parse(f)]
    R = load_ref()                  # None: no internal checker, no report
    entries, model, report, st = [], [], [], collections.Counter()
    for b in blocks:
        e = struct(b)
        txt = card(b)
        entries.append([re.sub(r'^\d+\.', '', b['hw']), txt, 'syr'])   # homonym numbers stay in the model and RDF
        model.append(e)
        if R is not None:
            c = check(e, b, R)          # report only: nothing of the reference lists goes into data/
            st['hw ' + (c['src'] or '−')] += 1
            st['vowels ' + c['vow']] += 1
            st['words?'] += len(c['unknown'])
            report.append(f"{b['hw']:<16} {c['src'] or '−':<10}"
                          + (f" vow≠ {'/'.join(c['cands'])}" if c['vow'] == 'differ' else '')
                          + (f"  ? {' '.join(w + ('≈' + '/'.join(c['near'][w]) if w in c['near'] else '') for w in c['unknown'])}" if c['unknown'] else ''))
    if dry:
        for x in entries:
            print('────', x[0]); print(x[1].replace('\x0b', '‹').replace('\x0c', '›').replace('\x02', '').replace('\x03', '')
                                     .replace('\x0e', '').replace('\x0f', '').replace('\x10', '').replace('\x11', '')
                                     .replace('⁣', '  • ').split('\x12')[0])
    if report:
        print('\n'.join(report)); print(dict(st))
    if dry:
        return
    jp, sp = os.path.join(DATA, 'psm.json'), os.path.join(DATA, 'psm-struct.json')
    D = json.load(open(jp, encoding='utf-8'))
    S = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else []
    new = {(e['hw'], tuple(e['page'])) for e in model}
    if S and len(new) < len(S):
        keep = [i for i, s in enumerate(S) if (s['hw'], tuple(s['page'])) not in new]
        D['entries'] = [D['entries'][i] for i in keep] + entries
        S = [S[i] for i in keep] + model
    else:                           # first build: the sources cover the whole old file
        D['entries'], S = entries, model
    order = sorted(range(len(S)), key=lambda i: (S[i]['page'][0], i))
    D['entries'] = [D['entries'][i] for i in order]
    S = [S[i] for i in order]
    json.dump(D, open(jp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(S, open(sp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(entries)} entries -> data/psm.json ({len(D["entries"])} total), data/psm-struct.json')


if __name__ == '__main__':
    main(sys.argv[1:])
