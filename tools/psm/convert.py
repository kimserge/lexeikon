#!/usr/bin/env python3
"""Payne Smith (b-psm): one-time conversion of the old cards in data/psm.json
into page sources tools/psm/src/pNNN.txt (format: see build.py).

The old card is the OCR layout of the book: header, forms, labels and gloss
run together in the first line; examples are \\x04syr \\x0etranslation\\x0f\\x05;
stems (Ethpe., Pa. …) and «Derivatives» may start a line or follow a full stop.
This script splits them into the tagged lines of the Künzle / Tchoubinof model.
The result is meant to be proofread and then edited by hand: build.py reads only src/.

usage: python3 tools/psm/convert.py            (writes tools/psm/src/pNNN.txt)
"""
import json, os, re, sys, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(os.path.dirname(__file__), 'src')

SYW = r'[ܐ-ݏ̀-ͯـ‌‍]+'
SY = re.compile(SYW)
GR = re.compile(r'[Ͱ-Ͽἀ-῿]')
# stems of the verb: a label that opens a new sense
STEM = ('Pe.', 'Peal', 'Ethpe.', 'Ethpeel', 'Pa.', 'Pael', 'Ethpa.', 'Ethpaal', 'Aph.', 'Aphel', 'Ettaph.',
        'Ettaphal', 'Shaph.', 'Eshtaph.', 'Palp.', 'Pali.', 'Ethpalp.', 'Ethpali.', 'Pass. part.', 'Act. part.')
XREF = ('Derivatives', 'Derivatives,', 'Derivative', 'Derivative,', 'Cognate', 'Cognate,', 'Cognates', 'Cognates,')
# labels that belong to a form (stay in the header when a Syriac form follows)
ETYM = ('Pers.', 'Ar.', 'Arab.', 'Heb.', 'Germ.', 'Chald.', 'Lat.', 'Gr.', 'Turk.', 'Copt.', 'Arm.', 'Assyr.')


def lab(s):
    return '_' + s.strip() + '_'


def tokens(line):
    """split a line into ('L', label) / ('T', text) parts"""
    out = []
    for i, part in enumerate(re.split(r'\x02([^\x03]*)\x03', line)):
        if i % 2:
            out.append(('L', part))
        elif part:
            out.append(('T', part))
    return out


def head_split(line):
    """first line -> header (forms with inline labels), pos/etym labels, rest (gloss …)"""
    toks = tokens(line)
    head, pos = '', []
    i = 0
    while i < len(toks):
        kind, s = toks[i]
        if kind == 'L':
            nxt = toks[i + 1][1] if i + 1 < len(toks) and toks[i + 1][0] == 'T' else ''
            if s.startswith('rt') and i + 1 < len(toks) and toks[i + 1][0] == 'T':
                m = re.match(r'^\s*((?:↗\s*)?' + SYW + r')\.?\s*', toks[i + 1][1])
                if m:                       # «rt. ↗ ܐܡܪ.» inside the header: a reference of the card
                    pos.append('\x02' + '_rt._ ' + m.group(1))
                    toks[i + 1] = ('T', toks[i + 1][1][m.end():])
                    i += 1
                    if not toks[i][1].strip():
                        i += 1
                    continue
            if s.rstrip(',') in XREF or s.startswith('rt') or s in STEM:
                break
            if SY.match(nxt.lstrip(' ,')) or re.match(r'\s*̈', nxt):    # label of a form: «pl. ܐ̈ܡܝܪܐ»
                head += ' ' + lab(s) + ' '
            else:
                pos.append(s)
            i += 1
            continue
        # text: take Syriac words, «or», «and», «&c.», «=», (?Lê), commas; stop at a gloss word
        m = re.match(r'^((?:\s*(?:' + SYW + r'(?:\s*\(\?Lê\))?|or|and|&c\.?|=|,|—|\(\?Lê\)|̈' + SYW + r'?))*)(.*)$', s, re.S)
        head += m.group(1)
        rest = m.group(2)
        if rest.strip():
            # Greek etymon right after the header: «ἀήρ, air»
            g = re.match(r'^\s*((?:[Ͱ-Ͽἀ-῿]+[\s,]*)+)', rest)
            if g:
                pos.append('\x01' + g.group(1).strip(' ,'))
                rest = rest[g.end():]
            toks[i] = ('T', rest)
            break
        i += 1
    else:
        head = re.sub(r'\s+', ' ', head).strip(' ,')
        m = re.search(r'\s+(or|and|=|—)$', head)
        if m:
            return head[:m.start()], pos, [('T', m.group(1))]
        return head, pos, []
    head = re.sub(r'\s+', ' ', head).strip(' ,')
    m = re.search(r'\s+(or|and|=|—)$', head)       # a connector belongs to what follows
    if m:
        head = head[:m.start()]
        toks[i] = ('T', m.group(1) + ' ' + toks[i][1].lstrip())
    return head, pos, toks[i:]


def detok(toks):
    return ''.join(lab(s) if k == 'L' else s for k, s in toks)


def split_stems(text):
    """«… cf. ܙܒܝܢܬܐ. _Ethpe._ ܐܶܙܕܒܶܢ to be bought. _Pa._ …» -> pieces starting with a stem label"""
    pat = r'(?:(?<=^)|(?<=[.;:]\s))(?=_(?:' + '|'.join(re.escape(x) for x in STEM + XREF) + r')_)'
    return [p.strip() for p in re.split(pat, text) if p.strip()]


def refs(text):
    """move «rt. ↗ X», «see ↗ X», «Derivatives …» to R lines; return (text, [R …])"""
    R = []
    def take(m):
        R.append(m.group(0).strip(' ;.'))
        return ' '
    text = re.sub(r'_rt\._\s*(?:↗\s*)?' + SYW + r'\.?', take, text)
    text = re.sub(r'(?:;\s*)?\bsee\s+(?:also\s+)?(?:↗\s*' + SYW + r'[\s,]*(?:or\s+)?)+\.?', take, text)
    return re.sub(r'\s+', ' ', text).strip(' ;'), R


def convert(hw, txt):
    body, _, tail = txt.partition('\x0b')
    pm = re.match(r'p\. ([\d–]+)\x0c(?:\x12([^\x13]*)\x13)?', tail)
    page, scan = pm.group(1), pm.group(2) or ''
    lines = body.rstrip('\n').split('\n')
    out = [f'= {hw} | {page}']
    head, pos, rest = head_split(lines[0])
    m = re.search(r'\s+(or|and|=|—)$', head)
    if m:
        head, rest = head[:m.start()], [('T', m.group(1) + ' ')] + rest
    out.append('H ' + head)
    ety = [p[1:] for p in pos if p.startswith('\x01')]
    R0 = [p[1:] for p in pos if p.startswith('\x02')]
    lb = [p for p in pos if not p.startswith(('\x01', '\x02'))]
    if lb or ety:
        out.append('P ' + ' '.join(lab(x) for x in lb) + (' {{' + ', '.join(ety) + '}}' if ety else ''))
    R = R0
    pieces = [detok(rest)] + lines[1:]
    for ln in pieces:
        if not ln.strip():
            continue
        if ln.startswith('\x04'):
            m = re.match(r'^\x04(.*?)\s*\x0e(.*)\x0f\s*\x05?$', ln)
            if m:
                out.append(f'X {m.group(1).strip()} | {m.group(2).strip()}')
            else:
                out.append('X ' + ln.strip('\x04\x05 '))
            continue
        ln = re.sub(r'\x02([^\x03]*)\x03', lambda m: lab(m.group(1)), ln)
        for p in split_stems(ln):
            p, r = refs(p)
            R += r
            if re.match(r'^(?:_cf\._|cf\.)\s*(?:↗\s*)?' + SYW + r'(?:[\s,]+(?:↗\s*)?' + SYW + r')*\.?$', p):
                R.append(p.rstrip('.'))
                continue
            m = re.match(r'^_(' + '|'.join(re.escape(x) for x in XREF) + r')_\s*(.*)$', p)
            if m:
                R.append(lab(m.group(1).rstrip(',')) + ' ' + m.group(2).strip(' .:—'))
                continue
            m = re.match(r'^_(' + '|'.join(re.escape(x) for x in STEM) + r')_\s*(.*)$', p)
            if m:
                out.append(f'G#{m.group(1).replace(" ", "\u00a0")} {m.group(2)}')   # NBSP inside a stem label
            elif p:
                out.append('G ' + p)
    out += ['R ' + r for r in R if r.strip()]
    if scan:
        out.append('S ' + scan)
    return '\n'.join(out)


def main():
    D = json.load(open(os.path.join(ROOT, 'data', 'psm.json'), encoding='utf-8'))
    if os.path.exists(os.path.join(ROOT, 'data', 'psm-struct.json')):
        sys.exit('data/psm.json is already in the new card format (built by build.py): nothing to convert')
    pages = collections.defaultdict(list)
    cnt = collections.Counter(hw for hw, _, _ in D['entries'])
    seen = collections.Counter()
    for hw, txt, _ in D['entries']:
        if cnt[hw] > 1:                     # homonyms are numbered by LexEikôn: 1.ܐܒ, 2.ܐܒ (as in b-tch)
            seen[hw] += 1
            hw = f'{seen[hw]}.{hw}'
        pg = int(re.search(r'\x0bp\. (\d+)', txt).group(1))
        pages[pg].append(convert(hw, txt))
    os.makedirs(SRC, exist_ok=True)
    for pg, bl in sorted(pages.items()):
        with open(os.path.join(SRC, f'p{pg:03d}.txt'), 'w', encoding='utf-8') as f:
            f.write(f'# Payne Smith, A Compendious Syriac Dictionary (1903), p. {pg}\n'
                    '# converted from the old card of data/psm.json by tools/psm/convert.py\n\n')
            f.write('\n\n'.join(bl) + '\n')
    print(f'{sum(len(v) for v in pages.values())} entries -> {len(pages)} pages in tools/psm/src')


if __name__ == '__main__':
    main()
