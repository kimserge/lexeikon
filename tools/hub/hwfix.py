"""Headword correction for Hübschmann OCR: the Armenian-script form is checked against
the Armenian headword lists in LexEikôn and against Hübschmann's own transliteration."""
import re, unicodedata

A2L = {'ա': 'a', 'բ': 'b', 'գ': 'g', 'դ': 'd', 'ե': 'e', 'զ': 'z', 'է': 'e', 'ը': 'e', 'թ': 't',
       'ժ': 'z', 'ի': 'i', 'լ': 'l', 'խ': 'x', 'ծ': 'c', 'կ': 'k', 'հ': 'h', 'ձ': 'j', 'ղ': 'l',
       'ճ': 'c', 'մ': 'm', 'յ': 'y', 'ն': 'n', 'շ': 's', 'ո': 'o', 'չ': 'c', 'պ': 'p', 'ջ': 'j',
       'ռ': 'r', 'ս': 's', 'վ': 'v', 'տ': 't', 'ր': 'r', 'ց': 'c', 'ւ': 'w', 'փ': 'p', 'ք': 'k',
       'օ': 'o', 'ֆ': 'f'}
ARMS = ''.join(sorted(set(A2L)))


def arm2lat(w):
    w = w.lower().replace('ու', 'u')
    return ''.join(A2L.get(c, '') for c in w)


def lat_norm(t):
    t = unicodedata.normalize('NFD', t)
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    t = t.replace('$', 's').replace('&', 's').replace('£', 'k').replace('?', 'r').replace('9', 't')
    t = t.lower()
    t = re.sub(r'-.*$', '', t)          # drop -em, -k etc. after the stem hyphen
    return re.sub(r'[^a-z]', '', t)


def lev(a, b):
    if a == b: return 0
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        c = [i]
        for j, y in enumerate(b, 1):
            c.append(min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (x != y)))
        p = c
    return p[-1]


class Fixer:
    def __init__(self, words):
        self.W = set(words)
        self.D = {}
        for w in self.W:
            for k in self._dels(w):
                self.D.setdefault(k, set()).add(w)

    @staticmethod
    def _dels(w):
        yield w
        for i in range(len(w)):
            yield w[:i] + w[i + 1:]

    def near(self, w):
        out = set()
        for k in self._dels(w):
            out |= self.D.get(k, set())
        return {x for x in out if lev(x, w) <= 1}

    def fix(self, ocr, tr):
        """-> (headword, status) status: lex (found), fixed (corrected), ocr (kept unverified)"""
        h = re.sub(r'[^ա-և\-]', '', (ocr or '').lower()).strip('-')
        t = lat_norm(tr or '')
        base = h.split('-')[0] if h else ''
        cap0 = bool(ocr) and '\u0531' <= ocr.lstrip('[(«')[:1] <= '\u0556'
        if base in self.W:
            return (base[:1].upper() + base[1:]) if cap0 else base, 'lex'
        cands = self.near(base) if base else set()
        best = None
        own = lev(arm2lat(base), t) if t else 9
        for c in cands:
            s = lev(arm2lat(c), t) if t else 9
            if s < own and (best is None or s < best[0]):
                best = (s, c)
        cap = bool(ocr) and '\u0531' <= ocr.lstrip('[(«')[:1] <= '\u0556'
        C = lambda w: (w[:1].upper() + w[1:]) if cap and w else w
        if best and best[0] == 0 and len(t) >= 3:   # the transliteration must confirm the correction exactly
            return C(best[1]), 'fixed'
        return C(base), 'ocr' if base not in self.W else 'lex'


# Hübschmann transliteration (diacritics often lost in OCR) -> Armenian script candidates
L2A = [('ou', ['ու']), ('u', ['ու', 'ւ']), ('t\'', ['թ']), ('tʻ', ['թ']), ('cʻ', ['ց']), ('čʻ', ['չ']),
       ('pʻ', ['փ']), ('kʻ', ['ք']), ('a', ['ա']), ('b', ['բ']), ('g', ['գ']), ('d', ['դ']),
       ('e', ['ե', 'է', 'ը']), ('ē', ['է']), ('ə', ['ը']), ('z', ['զ', 'ժ', 'խ']), ('ž', ['ժ']),
       ('t', ['տ', 'թ']), ('i', ['ի']), ('l', ['լ', 'ղ']), ('ł', ['ղ']), ('x', ['խ']), ('c', ['ց', 'ծ', 'չ', 'ճ']),
       ('k', ['կ', 'ք']), ('h', ['հ']), ('j', ['ջ', 'ձ']), ('m', ['մ']), ('y', ['յ']), ('n', ['ն']),
       ('š', ['շ']), ('s', ['ս', 'շ']), ('o', ['ո', 'օ']), ('č', ['չ', 'ճ']), ('p', ['պ', 'փ']), ('ǰ', ['ջ']),
       ('ṙ', ['ռ']), ('r', ['ր', 'ռ']), ('v', ['վ', 'ւ']), ('w', ['ւ']), ('f', ['ֆ']), ('ō', ['օ'])]


def tr2arm(tr, words, limit=4000):
    """-> (armenian, found_in_lexicon) or (None, False)"""
    t = unicodedata.normalize('NFC', (tr or '').lower())
    t = re.sub(r"-.*$", '', t).strip(".,;:'’‘")
    t = t.replace('$', 'š').replace('&', 'š').replace('£', 'k')
    if not re.fullmatch(r"[a-zəžłčšǰṙēōʻ']{2,20}", t):
        return None, False
    seq, i = [], 0
    while i < len(t):
        for k, v in L2A:
            if t.startswith(k, i):
                seq.append(v); i += len(k); break
        else:
            i += 1
    n = 1
    for v in seq: n *= len(v)
    if n <= limit:
        import itertools
        for comb in itertools.product(*seq):
            w = ''.join(comb)
            if w in words:
                return w, True
    return ''.join(v[0] for v in seq), False


# Hübschmann's own transliteration (with diacritics, as in his Wortregister) -> Armenian
H_MULTI = [("t'", 'թ'), ('tʻ', 'թ'), ('t‘', 'թ'), ('ť', 'թ'), ("p'", 'փ'), ('pʻ', 'փ'), ('p‘', 'փ'),
           ("k'", 'ք'), ('kʻ', 'ք'), ('k‘', 'ք'), ("č'", 'չ'), ('čʻ', 'չ'), ('č‘', 'չ'), ("c'", 'ց'),
           ('cʻ', 'ց'), ('c‘', 'ց'), ('ć', 'ց'), ('ł', 'ղ'), ('č', 'ճ'), ('ǰ', 'ջ'), ('ṙ', 'ռ'), ('ř', 'ռ'),
           ('š', 'շ'), ('ž', 'ժ'), ('ē', 'է'), ('ê', 'է'), ('ə', 'ը'), ('ō', 'օ'), ('ô', 'օ'), ('ó', 'օ'),
           ('iu', 'իւ'), ('u', 'ու'), ('w', 'ւ')]
H_ONE = {'a': ['ա'], 'b': ['բ'], 'g': ['գ'], 'd': ['դ'], 'e': ['ե', 'է'], 'z': ['զ', 'ժ'], 'i': ['ի'],
         'l': ['լ', 'ղ'], 'x': ['խ'], 'c': ['ծ', 'ց'], 'k': ['կ', 'ք'], 'h': ['հ'], 'j': ['ձ', 'ջ'],
         'm': ['մ'], 'y': ['յ'], 'n': ['ն'], 'o': ['ո', 'օ'], 'p': ['պ', 'փ'], 's': ['ս', 'շ'],
         't': ['տ', 'թ'], 'r': ['ր', 'ռ'], 'v': ['վ', 'ւ'], 'f': ['ֆ'], 'é': ['է'], 'è': ['է'],
         'á': ['ա'], 'à': ['ա'], 'í': ['ի'], 'ú': ['ու']}


def hub2arm(tr, words, limit=2000):
    """Hübschmann transliteration -> (Armenian, found in the word lists); letters with diacritics
    are unambiguous, plain letters try their alternatives against the word lists"""
    t = unicodedata.normalize('NFC', tr.strip(".,;:()?")).replace('’', "'").replace('ʼ', "'")
    cap = t[:1].isupper()
    t = t.lower().split('-')[0]
    seq, i = [], 0
    while i < len(t):
        for k, v in H_MULTI:
            if t.startswith(k, i):
                seq.append([v]); i += len(k); break
        else:
            c = t[i]
            if c in H_ONE: seq.append(H_ONE[c])
            elif c.isalpha(): return None, False
            i += 1
    if not seq: return None, False
    n = 1
    for v in seq: n *= len(v)
    out = None
    if n <= limit:
        import itertools
        for comb in itertools.product(*seq):
            w = ''.join(comb)
            if w in words:
                out = w; break
    found = out is not None
    if out is None:
        out = ''.join(v[0] for v in seq)
    if cap: out = out[:1].upper() + out[1:]
    return out, found


def hub_choose(tr, words, ocr='', limit=2000):
    """best Armenian form for Hübschmann's transliteration: the strict reading, or a word of the
    lists that differs in plain letters (lost diacritics), weighed against the OCR Armenian form.
    -> (form, status) status: reg-lex (in the word lists) / reg (strict reading)"""
    t = unicodedata.normalize('NFC', tr.strip(".,;:()?")).replace('’', "'").replace('ʼ', "'")
    cap = t[:1].isupper()
    t = t.lower().split('-')[0]
    seq, i = [], 0
    while i < len(t):
        for k, v in H_MULTI:
            if t.startswith(k, i):
                seq.append([v]); i += len(k); break
        else:
            c = t[i]
            if c in H_ONE: seq.append(H_ONE[c])
            elif c.isalpha(): return None, None
            i += 1
    if not seq: return None, None
    import itertools
    n = 1
    for v in seq: n *= len(v)
    prim = ''.join(v[0] for v in seq)
    cands = {prim: 0}
    if n <= limit:
        for comb in itertools.product(*seq):
            w = ''.join(comb)
            if w in words:
                cands[w] = sum(1 for c, v in zip(comb, seq) if c != v[0])
    o = re.sub(r'[^ա-և]', '', (ocr or '').lower())
    def score(w):
        return cands[w] + (lev(w, o) if o else 0) - (0.9 if w in words else 0)
    best = min(cands, key=lambda w: (score(w), cands[w]))
    out = (best[:1].upper() + best[1:]) if cap else best
    return out, ('reg-lex' if best in words else 'reg')


def marks(w):
    d = unicodedata.normalize('NFD', w)
    return sum(1 for c in d if unicodedata.category(c) == 'Mn') + len(re.findall(r"[ʻʼ'‘’łəšžčǰṙ]", w))
