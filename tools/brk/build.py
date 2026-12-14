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
    """'ON 87₂₁, 127₄, Bh ad Ex 25₆' -> ['ON 87₂₁', 'ON 127₄', 'Bh ad Ex 25₆']: each place (page with line
    number, column A–F, u / pu) with the siglum run before it; a bare place takes the last siglum"""
    out, sig, buf = [], '', []
    for w in re.sub(r'\([^()]*\)', ' ', s).split():
        buf.append(w)
        if is_place(w):
            j = len(buf) - 1
            while j > 0 and sig_like(buf[j - 1]) and buf[j - 1] not in ('=', 'cf.') and (buf[j - 1] == 'ψ' or not re.search(r'[ܐ-ݏ\u0370-\u03ff\u1f00-\u1fff\u0590-\u05ff]', buf[j - 1])):
                j -= 1
            head = ' '.join(buf[j:-1])
            if head and not re.fullmatch(r'[\d\s]+', head):
                sig = head
            elif sig:                       # «4 13₇» after «am 3 364₅»: new volume, same siglum
                head = (re.sub(r'\s+\d+$', '', sig) + ' ' + head) if head else sig
            out.append((head + ' ' + w.rstrip(',;.)')).strip())
            buf = []
    return out


LOW = {'am', 'asd', 'dap', 'apap', 'to', 'car', 'chr', 'ce', 'gr', 'comt', 'ad', 'an', 'ed', 'min', 'in', 'de', 'af',
       'ib.', 'cf.', 'l.', 'v.', 's.', 'sap.', 'div.', 'Ap', '='}
NUM = re.compile(r'^\(?\d+[a-d*]?(?:[₀-₉]+(?:\.[₀-₉]+)*|u|pu|apu)?[A-F]?[,;.)]*$|^[₀-₉]+[,;.)]*$')


def is_place(t):
    return bool(re.match(r'^\d+[a-d*]?(?:[₀-₉]+(?:\.[₀-₉]+)*|u|pu|apu|[A-F])[,;.)]*$', t))


GLOSSW = {'Januarius', 'Februarius', 'Martius', 'Aprilis', 'Maius', 'Junius', 'Julius', 'Augustus', 'September',
          'October', 'November', 'December', 'Sabellianorum', 'Persas', 'Veneris', 'Noae', 'Moslemici'}


def sig_like(t):
    t = t.rstrip(',;')
    if t in GLOSSW:             # a capitalised Latin word of the gloss (mensis Augustus), not a siglum
        return False
    return (t in LOW or t.rstrip('.') in LOW or bool(NUM.match(t)) or bool(re.match(r'^[A-ZÄÖÜŠψΨ][A-Za-zÄÖÜäöüŠšŞŞ²³.ʿʾ]*$', t))
            or bool(re.match(r'^\d+[A-Za-z]+$', t)))          # 2Mcc, 1Sm


def split_loci(t):
    """'tussis Geop 104₂₀, Dion T 116₆' -> ('tussis', 'Geop 104₂₀, Dion T 116₆'): the loci begin at the
    first source siglum (with its volume) that leads to a place (page with line number, column A–F, u/pu)"""
    w = t.split(' ')
    dep, d = [], 0                  # bracket depth before each word: never split inside ( … ) or [ … ]
    for x in w:
        dep.append(d)
        d = max(0, d + x.count('(') + x.count('[') - x.count(')') - x.count(']'))
    for k, x in enumerate(w):
        if is_place(x):
            j = k
            while j > 0 and dep[j - 1] == 0 and sig_like(w[j - 1]) and (w[j - 1] in ('ψ', 'Ψ') or not re.search(r'[ܐ-ݏ\u0370-\u03ff\u1f00-\u1fff\u0590-\u05ff]', w[j - 1])):
                j -= 1
            if j == k or dep[j] > 0:    # a bare number, or a locus inside brackets: part of the text
                continue
            return ' '.join(w[:j]).strip(), ' '.join(w[j:]).strip()
    return t.strip(), ''


SEQ = re.compile(r'(?<![\w.])s\.\s+(?=[ܐ-ܯ])')


def sequente(t):
    """«s. ܒ cruciavit», «s. ܢܦܫܗ et abs. insaniam simulavit»: s. = sequente, the verb with its preposition or
    object — a sense with its construction (as «with ܡܶܢ» in Payne Smith), not an example: «s.» as a label"""
    return SEQ.sub('_s._ ', t)


def constructions(t):
    """[(governed Syriac, also absolute?)] of a gloss"""
    out = []
    for m in re.finditer(r'(?<![\w.])_?s\._?\s+(' + SYW + r'(?:\s+' + SYW + r')?)', t):
        tail = t[m.end():m.end() + 14]
        out.append((m.group(1), bool(re.match(r'\s*(?:et|vel)\s+_?abs\.', tail))))
    return out


def pieces(t):
    """a sense line -> [(sub, gloss, loci)]: the head of the sense (number, labels, forms) and its
    sub-senses a. b. c. … in alphabetical sequence (a «f.» out of sequence stays a label)"""
    cuts, exp = [], 'a'
    for m in re.finditer(r'(?:^|(?<=\s))_?([a-h])\._?(?=\s)', t):
        if m.group(1) == exp:
            cuts.append(m.start()); exp = chr(ord(exp) + 1)
    if not cuts:
        return [('',) + split_loci(t)]
    out = []
    head = t[:cuts[0]].strip()
    if head:
        out.append(('',) + split_loci(head))
    for i, c in enumerate(cuts):
        seg = t[c:cuts[i + 1] if i + 1 < len(cuts) else len(t)].strip()
        seg = re.sub(r'^_([a-h]\.)_', r'\1', seg)
        out.append((seg[0],) + split_loci(seg))
    return out


def struct(b):
    e = {'hw': b['hw'], 'lemma': re.sub(r'^\d+\.\s*', '', b['hw']), 'page': b['page'], 'labels': [], 'gender': [],
         'pos': [], 'senses': [], 'notes': [], 'scan': []}
    for tag, rest in b['lines']:
        if tag == 'W':
            e['vocalized'] = rest.strip()
        elif tag == 'H':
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
            for sub, g, loc in pieces(rest[m.end():] if m else rest):
                if sub:                         # sub-sense a. b. …: a sense of its own (n = 1a, 1b …)
                    s = {'n': e['senses'][-1]['n'].rstrip('abcdefgh') + sub, 'stem': e['senses'][-1]['stem'],
                         'def': '', 'loci': [], 'sub': True}
                    e['senses'].append(s)
                    g = re.sub(r'^[a-h]\.\s*', '', g)
                s['def'] = nodot((s['def'] + ' ' + plain(g)).strip()) if g else s['def']
                for gov, ab in constructions(g or ''):
                    s.setdefault('cx', []).append({'governs': gov, 'absolute': ab})
                s['loci'] += loci(plain(loc))
        elif tag == 'N':
            e['notes'].append(plain(rest))
        if tag.startswith('G') or tag in ('N', 'E'):
            e.setdefault('xrefs', []).extend(re.findall(r'↗\s*(' + SYW + ')', rest))
        elif tag == 'S':
            e['scan'] += [x for x in rest.split(';') if x]
    if not e['pos'] and e['gender']:
        e['pos'] = ['noun']
    return e


def body(b, lines):
    """the card's text without the page line: header; labels chip (+ vowel class) and the book's parenthesis
    in grey; senses (stem as a chip at the line start); notes in grey"""
    hw = re.sub(r'^\d+\.\s*', '', b['hw'])
    H = [r.strip() for t, r in lines if t == 'H']
    if H and not re.match(r'[ܐ-ݏ]', H[0]):        # an H line of the old pages without the headword: «pl. …»
        H[0] = hw + ' ' + H[0]
    head = [mark(h) for h in H] or [r.strip() for t, r in lines if t == 'W'] or [hw]
    out = [head[0]]
    P = ' '.join(mark(r) for t, r in lines if t == 'P')
    V = ' '.join('\x02' + r.strip() + '\x03' for t, r in lines if t == 'V')
    E = ' '.join(r.strip() for t, r in lines if t == 'E')
    lab = ' '.join(x for x in [P, V] if x)
    if lab or E:
        out.append(' '.join(x for x in [lab, ('\x0e' + mark(E) + '\x0f') if E else ''] if x))
    out += senses(lines)
    return out


def senses(lines):
    out = []
    for t, r in lines:
        if t.startswith('G'):                   # gloss line; its loci on their own line under it (technical, grey)
            stem = t[2:].replace('\u00a0', ' ') if t.startswith('G#') else ''
            first = True
            for sub, g, loc in pieces(r):       # sub-senses a. b. …: indented lines (\ue051), loci under them
                g, loc = nodot(g), nodot(loc)
                ind = '\ue051' if sub else ''
                if g:
                    out.append(ind + ('\x02' + stem + '\x03 ' if stem and first else '') + mark(sequente(g)))
                    first = False
                if loc:
                    if first and stem:
                        out.append('\x02' + stem + '\x03'); first = False
                    out.append(ind + '\x0b' + mark(loc) + '\x0c')
        elif t == 'N':
            out.append('\x0e' + mark(r.strip()) + '\x0f')
    return out


def card(b):
    """a root's card holds the article as printed: the verb, its derived words as sub-cards (each line
    \ue052 + head; every derived word keeps its own card too), then the derived stems; blank line; page + scan"""
    moved = [id(x) for x in b.get('moved', [])]
    own = [x for x in b['lines'] if id(x) not in moved]
    out = body(b, own)
    pages, sc = [b['page']], [r for t, r in b['lines'] if t == 'S']
    for s in b.get('subs', []):
        sb = body(s, s['lines'])
        out += ['\ue052' + sb[0]] + sb[1:]
        pages.append(s['page']); sc += [r for t, r in s['lines'] if t == 'S']
    if moved:
        out += senses([x for x in b['lines'] if id(x) in moved])
    if b.get('root'):                       # a sub-card's own card: the article (root's card) it belongs to
        out += ['in art. ↗ ' + b['root']]
    a, c = min(p[0] for p in pages), max(p[1] for p in pages)
    sc = ';'.join(sc)
    out += ['', '\x0bp. ' + (str(a) if a == c else f'{a}–{c}') + '\x0c' + (f'\x12{sc}\x13' if sc else '')]
    return '\n'.join(out)


def levels(blocks):
    """the printed level of each block's first line (levels.json, from scan.py: True = at the column margin,
    a root or main entry; False = indented, a derived word or a continuation); per page in block order"""
    lv = json.load(open(os.path.join(HERE, 'levels.json'))) if os.path.exists(os.path.join(HERE, 'levels.json')) else {}
    seen, cnt = {}, {}
    for b in blocks:
        cnt[b['page'][0]] = cnt.get(b['page'][0], 0) + 1
    for b in blocks:
        p = b['page'][0]; k = seen.get(p, 0); seen[p] = k + 1
        v = lv.get(str(p))
        b['top'] = v[k] if v and k < len(v) and len(v) == cnt[p] else None
    return blocks


def group(blocks):
    """an article as printed: the derived words set indented after a root (up to the next entry at the margin)
    are its sub-cards; where the levels are unknown, the derived words sharing the root's consonants"""
    for k, b in enumerate(blocks):
        h = _root(b['hw'])
        if not (b.get('top') or (b.get('top') is None and h)):
            continue
        subs = []
        for s in blocks[k + 1:k + 60]:
            if s.get('top') is not None:
                if s['top']:
                    break
            else:
                w = re.sub(r'^\d+\.\s*', '', s['hw'])
                if not h or _root(s['hw']) or s['page'][0] - b['page'][1] > 3 or not _sub(h, w):
                    break
            subs.append(s)
            s['root'] = re.sub(r'^\d+\.\s*', '', b['hw'])
        if subs:
            b['subs'] = subs
            b['page'] = [b['page'][0], max(b['page'][1], max(x['page'][1] for x in subs))]
    return blocks


XR = re.compile(r'\b(i\. q\.|leg\.|cf\.|l\.|v\.)\s+(?=[ܐ-ܯ])')


def xrefs(blocks):
    """«id.» -> «id. ↗ previous headword» (as Tchoubinof); i. q. / leg. / cf. / v. + Syriac -> ↗ before the word"""
    for i, b in enumerate(blocks):
        prev = re.sub(r'^\d+\.\s*', '', blocks[i - 1]['hw']) if i else ''
        L = []
        for t, r in b['lines']:
            if t.startswith('G') or t in ('N', 'E'):
                r = XR.sub(lambda m: m.group(1) + ' ↗ ', r)
                if prev and t.startswith('G'):
                    r = re.sub(r'^((?:\d+\.\s*)?)id\.(?=\s|$)', lambda m: m.group(1) + 'id. ↗ ' + prev, r)
            L.append((t, r))
        b['lines'] = L


def pnum(f):
    return int(re.findall(r'\d+', os.path.basename(f))[0])


CONT = re.compile(r'^\(cont\. p\. (\d+)\)')


def merge(blocks):
    """an article running over a page break is one card: the block «N (cont. p. X)» opening a page is
    joined to the last block of page X (its lines appended, the note dropped, the page range widened)"""
    out, last = [], {}
    for b in blocks:
        m = next((CONT.match(r) for t, r in b['lines'] if t == 'N' and CONT.match(r)), None)
        prev = last.get(int(m.group(1))) if m else None
        if prev is not None and prev['page'][1] == int(m.group(1)):
            add = [(t, r) for t, r in b['lines'] if not (t == 'N' and CONT.match(r))]
            G = [i for i, (t, _) in enumerate(prev['lines']) if t.startswith('G')]
            if add and add[0][0] == 'G' and not re.match(r'\d+\.', add[0][1]) and G and \
                    all(t == 'S' for t, _ in prev['lines'][G[-1] + 1:]):
                t, r = prev['lines'][G[-1]]             # the sense broken by the page: one line again
                prev['lines'][G[-1]] = (t, r.rstrip() + ' ' + add.pop(0)[1].strip())
            prev['lines'] += add
            prev['page'] = [prev['page'][0], b['page'][1]]
            last[b['page'][1]] = prev
            continue
        out.append(b)
        last[b['page'][1]] = b
    return out


WEAK = set('ܐܘܝ')
def _root(hw):
    h = re.sub(r'^\d+\.\s*', '', hw)
    ok = (' ' not in h and '⟨' not in h and 2 <= len(h) <= 4 and h[-1] != 'ܐ' and not h.endswith('ܐܝܬ')
          and not (len(h) == 4 and h[2] in 'ܘܝ'))       # ܐܒܝܕ, ܕܪܝܟ: adjectives, not roots
    return h if ok else None
def _sub(root, w):
    i = 0
    for k, c in enumerate(root):
        j = w.find(c, i)
        if j < 0:
            if c in WEAK: continue
            if k and c == root[k - 1]: continue         # geminate ܪܟܟ in ܪܘܟܟܐ / ܪܟܝܟܐ
            return False
        i = j + 1
    return True
def stems(blocks):
    """Brockelmann prints the derived stems (Etpe., Pa., Af. …) after the last noun of the root; on the
    card they belong to the verb: the lines from the first «G#Stem.» on move to the nearest preceding
    root (bare consonants, within 3 pages) whose consonants the noun contains in order"""
    for k, b in enumerate(blocks):
        if _root(b['hw']):
            continue
        i = next((i for i, (t, _) in enumerate(b['lines']) if t.startswith('G#')), None)
        if i is None:
            continue
        for r in reversed(blocks[max(0, k - 30):k]):
            h = _root(r['hw'])
            if h and b['page'][0] - r['page'][1] <= 3 and _sub(h, re.sub(r'^\d+\.\s*', '', b['hw'])):
                mv = [x for x in b['lines'][i:] if x[0] != 'S']
                b['lines'] = b['lines'][:i] + [x for x in b['lines'][i:] if x[0] == 'S']
                j = max([n for n, (t, _) in enumerate(r['lines']) if t != 'S'] + [-1]) + 1
                r['lines'][j:j] = mv
                r.setdefault('moved', []).extend(mv)
                r['page'] = [r['page'][0], max(r['page'][1], b['page'][1])]
                break
    return blocks


def main(argv):
    dry = '-n' in argv
    allf = sorted(glob.glob(os.path.join(HERE, 'src', 'p*.txt')), key=pnum)
    files = [a for a in argv if a != '-n'] or allf
    want = {pnum(f) for f in files}
    allb = group(stems(merge(levels([b for f in allf for b in parse(f)]))))
    xrefs(allb)
    blocks = [b for b in allb if any(p in want for p in range(b['page'][0], b['page'][1] + 1))]
    entries = [[re.sub(r'^\d+\.\s*', '', b['hw']), card(b)] for b in blocks]
    model = [struct(b) for b in blocks]
    if dry:
        for x in entries:
            print('────', x[0]); print(re.sub(r'[\x02\x03\x0e\x0f]', '', x[1]).replace('\x0b', '‹').replace('\x0c', '›').split('\x12')[0])
        return
    jp, sp = os.path.join(DATA, 'brk.json'), os.path.join(DATA, 'brk-struct.json')
    D = json.load(open(jp, encoding='utf-8'))
    S = json.load(open(sp, encoding='utf-8')) if os.path.exists(sp) else []
    spans = [tuple(e['page']) for e in model]
    hit = lambda p: any(p[0] <= b and a <= p[1] for a, b in spans)
    if S and len(files) < len(allf):
        keep = [i for i, s in enumerate(S) if not hit(s['page'])]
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
