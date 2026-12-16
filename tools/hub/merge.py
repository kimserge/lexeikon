#!/usr/bin/env python3
"""Merge three OCR readings of Hübschmann, word by word, keeping the layout of pass 1.
  pass 1  Tesseract hye+deu+grc+lat+syr (heb on the Syriac pages): Armenian, page layout
  pass 0  archive.org text layer (Google OCR): Greek, Latin abbreviations, most diacritics
  pass 2  Tesseract script models Latin+Greek+Hebrew: transliteration diacritics, Hebrew
Each pass-1 word is aligned (difflib on diacritic-free keys over the whole page) with its
counterparts; Armenian stays from pass 1, Hebrew comes from pass 2, otherwise the readings vote
and, between readings that differ only in diacritics, the richer one wins.
usage: python3 merge.py PASS1DIR PASS0DIR PASS2DIR OUTDIR"""
import difflib, glob, os, re, sys, unicodedata

ARM = re.compile(r'[Ա-֏]')
GRK = re.compile(r'[Ͱ-Ͽἀ-῿]')
HEB = re.compile(r'[֐-׿]')


ABBR = set("""kurd arab syr pers phl np mp ap zd aw skr lat hebr aram bal afgh oss georg turk osm paz
    pehl sogd chald assyr mand ath kopt arm gr gen nom acc dat pl sg vgl var st jud talm neusyr
    neuarm altarm modernarm franz ital deutsch idg""".split())


def key(w):
    w = unicodedata.normalize('NFD', w.lower())
    return ''.join(c for c in w if c.isalnum() and unicodedata.category(c) != 'Mn')


def marks(w):
    d = unicodedata.normalize('NFD', w)
    return sum(1 for c in d if unicodedata.category(c) == 'Mn') + len(re.findall(r'[ʻʼʿʾłə]', w))


def align(A, B):
    """for each token of A the aligned token of B (or None)"""
    sm = difflib.SequenceMatcher(None, [key(x) for x in A], [key(x) for x in B], autojunk=False)
    m = [None] * len(A)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal' or (op == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                m[i1 + k] = B[j1 + k]
    return m


def pick(a, g, b):
    if ARM.search(a):
        return a
    if b and HEB.search(b) and not GRK.search(a):
        return b
    if GRK.search(a) and not (g and GRK.search(g)) and not (b and GRK.search(b)):
        lat = [x for x in (g, b) if x and key(x) in ABBR and x.endswith('.')]
        return lat[0] if lat else a          # Greek of pass 1, unless it was a Latin abbreviation
    C = [x for x in (a, g, b) if x]
    for x in C:                                   # two readings agree exactly
        if sum(1 for y in C if y == x) >= 2:
            rich = [y for y in C if key(y) == key(x) and marks(y) > marks(x)]
            return max(rich, key=marks) if rich else x
    if g and b and key(g) == key(b):
        return g if marks(g) >= marks(b) else b
    if g and GRK.search(g):
        return g
    if g and key(g) == key(a):
        return g if marks(g) >= marks(a) else a
    return g or b or a


def merge_page(t1, t0, t2):
    L1 = t1.split('\n')
    A = [w for l in L1 for w in l.split()]
    G = align(A, t0.split()) if t0 else [None] * len(A)
    B = align(A, t2.split()) if t2 else [None] * len(A)
    out, k = [], 0
    for l in L1:
        ws = l.split()
        out.append(' '.join(pick(w, G[k + i], B[k + i]) for i, w in enumerate(ws)))
        k += len(ws)
    return '\n'.join(out)


def main(d1, d0, d2, od):
    os.makedirs(od, exist_ok=True)
    rd = lambda d, f: open(os.path.join(d, f), encoding='utf-8').read() if os.path.exists(os.path.join(d, f)) else ''
    n = 0
    for f in sorted(os.path.basename(x) for x in glob.glob(os.path.join(d1, 'p*.txt'))):
        open(os.path.join(od, f), 'w', encoding='utf-8').write(merge_page(rd(d1, f), rd(d0, f), rd(d2, f)))
        n += 1
    print(n, 'pages')


if __name__ == '__main__':
    main(*sys.argv[1:5])
