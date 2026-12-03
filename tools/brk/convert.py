#!/usr/bin/env python3
"""One-time: Brockelmann cards (data/brk.json, pp. 788–790) and working transcriptions
(«## hw» files, <label>) -> page sources tools/brk/src/pNNN.txt (format: tools/brk/build.py).

usage: convert.py --json                 cards of data/brk.json (refuses once data/brk-struct.json exists)
       convert.py --hash FILE PAGE …     «## headword» transcription of one page
"""
import json, re, sys, os, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
STEMS = r'(?:Pe|Pa|Af|Etpe|Etpa|Ettaf|Šaf|Eštaf|Saf|Estaf|Palp|Etpalp|Pali|Etpali|Pe\. et Pa)\.'
HEAD_LAB = {'m.', 'f.', 'adi.', 'adj.', 'n.', 'pl.', 'abs.', 'pass.', 'c.'}


def lab(s):
    return re.sub(r'[\x02<]([^\x03>]*)[\x03>]', r'_\1_', s)


def paren(s):
    """length of the balanced parenthesis group at the start of s (0 if none)"""
    if not s.startswith('('):
        return 0
    d = 0
    for i, c in enumerate(s):
        d += c == '('
        d -= c == ')'
        if d == 0:
            return i + 1
    return 0


def lines_of(hw, text):
    out, first = [], True
    for l in text.split('\n'):
        if l.startswith('\x0b'):
            continue
        l = lab(l.replace('\u2060', '')).strip()
        if not l:
            continue
        if re.fullmatch(r'\(cont\. p\. \d+\)', l):
            out.append(('N', l)); continue
        m = re.match(r'^_(' + STEMS + r')_\s*(.*)$', l)
        if m:
            out.append(('G#' + m.group(1).replace(' ', ' '), m.group(2))); first = False; continue
        if first:
            first = False
            m = re.match(r'^(I{1,3}|IV|V)\s+', l)
            if m:                                   # homonymous roots of the book: I, II, III -> 1.hw, 2.hw …
                out.append(('#', str(['I', 'II', 'III', 'IV', 'V'].index(m.group(1)) + 1))); l = l[m.end():]
            m = re.match(r'^((?:_[^_]+_\s*(?:et\s+|,\s*)?)+)', l)
            P = ''
            if m and all(x in HEAD_LAB for x in re.findall(r'_([^_]+)_', m.group(1))):
                P, l = m.group(1).strip(), l[m.end():]
            if P:
                out.append(('P', P))
            n = paren(l)
            if n:
                out.append(('E', l[:n])); l = l[n:].strip()
            if re.fullmatch(r'[aeiou]', l.split(' ')[0] if l else '') and len(l.split(' ')[0]) == 1:   # verb class a / o / e
                out.append(('V', l[0])); l = l[1:].strip()
            if l:
                out.append(('G', l))
            continue
        if l.startswith('(') and l.endswith(')') and paren(l) == len(l) or re.fullmatch(r'\(.*leg\..*\)\.?', l):
            out.append(('N', l)); continue
        out.append(('G', l))
    return out


def write(page, entries):
    p = os.path.join(HERE, 'src', f'p{page:03d}.txt')
    with open(p, 'w', encoding='utf-8') as f:
        for hw, pg, L in entries:
            n = [r for t, r in L if t == '#']
            f.write(f'= {n[0] + "." if n else ""}{hw} | {pg}\n' + ''.join(f'{t} {r}\n' for t, r in L if t != '#') + '\n')
    print(p, len(entries))


def main(a):
    if a[0] == '--json':
        if os.path.exists(os.path.join(ROOT, 'data', 'brk-struct.json')):
            sys.exit('data/brk-struct.json exists: edit tools/brk/src instead')
        D = json.load(open(os.path.join(ROOT, 'data', 'brk.json')))['entries']
        by = collections.defaultdict(list)
        for hw, t in D:
            pg = re.search(r'\x0bp\. ([\d–]+)\x0c', t).group(1)
            by[int(pg.split('–')[0])].append((hw, pg, lines_of(hw, t)))
        for p, E in by.items():
            write(p, E)
    elif a[0] == '--hash':
        fn, page = a[1], int(a[2])
        E, cur = [], None
        for l in open(fn, encoding='utf-8'):
            if l.startswith('## '):
                cur = [l[3:].strip(), []]; E.append(cur)
            elif cur:
                cur[1].append(l.rstrip('\n'))
        write(page, [(h, str(page), lines_of(h, '\n'.join(t))) for h, t in E])


if __name__ == '__main__':
    main(sys.argv[1:])
