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
        if best and best[0] <= max(1, len(t) // 6):
            return C(best[1]), 'fixed'
        return C(base), 'ocr' if base not in self.W else 'lex'
