#!/usr/bin/env python3
"""Syriac reference word lists for proofreading the Syriac dictionaries of LexEikôn
(b-psm, b-brk, b-cos …). Used by their build scripts; nothing of it goes into data/.

Sources
  SEDRA (Beth Mardutho), as published openly on GitHub:
    - UniMorph syc (C. El-Khaissi, CC BY-SA 3.0): 31,972 lemmas with inflected forms,
      29,232 of them vocalised (West-Syriac vowel signs, as in our dictionaries);
    - ETCBC syrnt (D. Roorda, MIT; SEDRA export by G. A. Kiraz, J. W. Bennett):
      words, lexemes and roots of the Syriac New Testament.
  Sokoloff, A Syriac Lexicon (2009), optional and internal only: set SYR_SOK to the word list
  built outside the repository (copyright; never committed, never in RDF). Its «voc» holds the
  book's East-Syriac pointing mapped to West-Syriac signs (zqapa ā → ܳ, pthaha → ܰ, zlama → ܶ,
  hbasa on ܝ → ܺ, esasa on ܘ → ܽ, zqapa before a bare ܘ → ܰ «aw»).

  python3 tools/syr/ref.py --fetch      clones the two SEDRA repositories into tools/syr/cache
                                        (git-ignored) and builds tools/syr/cache/sedra.json

API
  R = load()                 -> object with .known(word) .vowels(word) .near(word)
  R.known(w)                 True if the consonantal skeleton (with or without the proclitics
                             ܘ ܕ ܠ ܒ, with or without final ܐ) is a SEDRA word/lexeme/root or a
                             Sokoloff form
  R.vowels(w)                ('match' | 'sok' | 'sok~' | 'differ' | 'none', [vocalisations]):
                             match = a SEDRA form; sok = a Sokoloff form; sok~ = agrees with a
                             Sokoloff form where both are pointed, with e = i (East zlama vs West
                             hbasa) and a vowel on the first letter ignored; the list gives SEDRA
                             forms, then Sokoloff ones prefixed «sok:»
  R.near(w)                  close SEDRA/Sokoloff skeletons (one letter changed, confusable
                             letters first: ܕ/ܪ, ܝ/ܢ, ܗ/ܚ …)
"""
import json, os, subprocess, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
VOW = set('ܰܳܶܺܽ')            # pthaha, zqapa, rbasa, hbasa, esasa
ALPH = 'ܐܒܓܕܗܘܙܚܛܝܟܠܡܢܣܥܦܨܩܪܫܬ'
CONF = [set(p) for p in ('ܕܪ', 'ܝܢ', 'ܗܚ', 'ܟܓ', 'ܬܛ', 'ܣܡ', 'ܥܓ', 'ܘܩ', 'ܒܟ', 'ܙܪ')]
PROC = ('ܘ', 'ܕ', 'ܠ', 'ܒ', 'ܘܕ', 'ܘܠ', 'ܘܒ', 'ܕܠ', 'ܕܒ', 'ܘܒܕ')


def cons(w):
    return ''.join(c for c in w if 'ܐ' <= c <= 'ܯ')


def _seg(v):
    out = []
    for c in v:
        if c in VOW and out:
            out[-1][1].add(c)
        elif 'ܐ' <= c <= 'ܯ':
            out.append([c, set()])
    return out


def _agree(a, b):
    """Pointed positions agree (e = i; first letter free): East-pointed Sokoloff vs West forms."""
    E = lambda x: {'ܺ' if c == 'ܶ' else c for c in x}
    A, B = _seg(a), _seg(b)
    return len(A) == len(B) and all(i == 0 or not x[1] or not y[1] or E(x[1]) == E(y[1])
                                    for i, (x, y) in enumerate(zip(A, B)))


def vocal(w):
    return ''.join(c for c in w if 'ܐ' <= c <= 'ܯ' or c in VOW)


def fetch():
    os.makedirs(CACHE, exist_ok=True)
    for repo in ('unimorph/syc', 'ETCBC/syrnt'):
        d = os.path.join(CACHE, repo.split('/')[1])
        if not os.path.exists(d):
            subprocess.run(['git', 'clone', '-q', '--depth', '1', f'https://github.com/{repo}', d], check=True)
    V, K = collections.defaultdict(set), set()
    for line in open(os.path.join(CACHE, 'syc', 'syc'), encoding='utf-8'):
        parts = line.rstrip('\n').split('\t')
        if len(parts) < 2:
            continue
        K.add(cons(parts[0]))
        for w in parts[1].split():
            v = vocal(w)
            K.add(cons(v))
            if any(c in VOW for c in v):
                V[cons(v)].add(v)
    for feat in ('word', 'lexeme', 'root'):
        for line in open(os.path.join(CACHE, 'syrnt', 'tf', '0.1', feat + '.tf'), encoding='utf-8'):
            if line[:1] and 'ܐ' <= line[0] <= 'ܯ':
                K.add(cons(line.strip()))
    K.discard('')
    json.dump({'cons': sorted(K), 'voc': {k: sorted(v) for k, v in V.items()}},
              open(os.path.join(CACHE, 'sedra.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'SEDRA: {len(K)} skeletons, {len(V)} with vocalisation -> tools/syr/cache/sedra.json')


class Ref:
    def __init__(self, sedra, sok):
        self.K = set(sedra['cons'])
        self.V = sedra['voc']
        self.S = (sok or {}).get('cons', set())
        self.SV = (sok or {}).get('voc', {})
        self.all = self.K | self.S

    def _in(self, s, pool):
        if s in pool or s + 'ܐ' in pool or (s.endswith('ܐ') and s[:-1] in pool):
            return True
        return any(s.startswith(p) and len(s) > len(p) + 1 and s[len(p):] in pool for p in PROC)

    def known(self, w):
        return self._in(cons(w), self.all)

    def source(self, w):
        s = cons(w)
        return ('sedra' if self._in(s, self.K) else '') + ('+sok' if self._in(s, self.S) else '')

    def vowels(self, w):
        v = vocal(w)
        if not any(c in VOW for c in v):
            return 'none', []
        cands = self.V.get(cons(v), [])
        sk = list(self.SV.get(cons(v), {}))
        if not cands and not sk:
            return 'none', []
        st = 'match' if v in cands else 'sok' if v in sk else 'sok~' if any(_agree(v, x) for x in sk) else 'differ'
        return st, cands + ['sok:' + x for x in sk]

    def near(self, w, n=3):
        s, out = cons(w), []
        for i, c in enumerate(s):
            for L in ALPH:
                if L != c and (t := s[:i] + L + s[i + 1:]) in self.all:
                    out.append((t, any({c, L} == p for p in CONF)))
        out.sort(key=lambda x: not x[1])
        return [t + ('*' if f else '') for t, f in out[:n]]


def load():
    p = os.path.join(CACHE, 'sedra.json')
    if not os.path.exists(p):
        return None
    sok = None
    sp = os.environ.get('SYR_SOK') or os.environ.get('PSM_SOK')
    if sp and os.path.exists(sp):
        W = json.load(open(sp, encoding='utf-8'))
        sok = {'cons': set(W['forms']) | set(W['lemmas']), 'voc': W.get('voc', {})}
    return Ref(json.load(open(p, encoding='utf-8')), sok)


if __name__ == '__main__':
    if '--fetch' in sys.argv:
        fetch()
