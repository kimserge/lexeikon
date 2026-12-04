#!/usr/bin/env python3
"""Künzle lexicon: build entries from transliterated page sources (tools/kun/src/pNNN.txt)
and merge them into data/kun.json.

Source format (blocks separated by blank lines):
  = <headword translit> | <page or page–page>
  H <header line>            Armenian translit, auto-converted («…» = keep literally)
  G <text line>              kept as is; `…` = Armenian translit; {fr|de} = French/German pair;
                             _…_ = italic label
  F <label> | <forms>        form line; forms auto-converted like H
In auto-converted text: references (Mt 1,1E …), M:/E:, Greek, [gzu]-type marks stay;
~TN~ = nomen sacrum (overlined capitals).
Usage: build.py src/p114.txt [...]   -> merges into data/kun.json (replaces same hw+page)
"""
import json, re, sys, os, unicodedata

LOW = {'a':'ա','b':'բ','g':'գ','d':'դ','e':'ե','z':'զ','ē':'է','ə':'ը','t\'':'թ','ž':'ժ','i':'ի','l':'լ',
       'x':'խ','c':'ծ','k':'կ','h':'հ','j':'ձ','ł':'ղ','č':'ճ','m':'մ','y':'յ','n':'ն','š':'շ','o':'ո',
       'č\'':'չ','p':'պ','ǰ':'ջ','ṙ':'ռ','s':'ս','v':'վ','t':'տ','r':'ր','c\'':'ց','w':'ւ','p\'':'փ',
       'k\'':'ք','ō':'օ','f':'ֆ'}
UP = {}
for k, v in LOW.items():
    UP[k[0].upper() + k[1:]] = v.upper()
MAP = {**LOW, **UP}
ACC = {'á':'a','é':'e','í':'i','ó':'o','ú':'u','ḗ':'ē','ǽ':'a'}
APOS = "'’ʻʼ`"

def tr(s):
    """transliteration -> Armenian (only letters; everything else kept)"""
    s = unicodedata.normalize('NFC', s.replace('r\u0304', 'ṙ').replace('R\u0304', 'Ṙ'))
    s = s.replace('ǰ', 'ǰ')
    out = []; i = 0
    while i < len(s):
        ch = s[i]
        acc = False
        if ch in ACC:
            ch = ACC[ch]; acc = True
        nxt = s[i+1] if i+1 < len(s) else ''
        if ch.lower() in 'tcčpk' and nxt and nxt in APOS:
            out.append(MAP[ch + "'"]); i += 2
        elif ch in MAP:
            out.append(MAP[ch]); i += 1
        elif ch == 'Ṙ':
            out.append('Ռ'); i += 1
        elif ch == '·':
            out.append('․'); i += 1
        else:
            out.append(ch); i += 1
        if acc:
            out.append('՛')
    return ''.join(out)

def ns(m, g=1):  # nomen sacrum
    return ''.join(c + '\u0305' for c in tr(m.group(g)).upper())

PROT = re.compile(r"«(.*?)»|~([^~]+)~|(\[[a-z]{0,2}zu\])|('[A-Z]\.)|\b((?:Mt|Mk|Lk|Jh)\.?)(?=[\s\d])|"
                  r"(?!\d\.[A-Za-z])(\d[\d,\-–]*(?:[a-e](?!['a-ln-zəēłčṙǰšžA-DF-LN-Z]|m(?!g))|[EM]|mg|\.\d[\d,\-–]*|[.\-–](?=[a-e](?!['a-ln-zəēłčṙǰšžA-DF-LN-Z]|m(?!g)))|\.mg)*)|\b([MED])(?=\s*[:\]/)])|(\bsec\.m\.)")

def auto(s):
    out = []; pos = 0
    for m in PROT.finditer(s):
        out.append(tr(s[pos:m.start()]))
        if m.group(1) is not None: out.append(m.group(1))
        elif m.group(2) is not None: out.append(ns(m, 2))
        else: out.append(m.group(0))
        pos = m.end()
    out.append(tr(s[pos:]))
    return ''.join(out)

def gline(s, lang):
    s = re.sub(r'`([^`]*)`', lambda m: auto(m.group(1)), s)
    s = re.sub(r'~([^~]+)~', ns, s)
    def pair(m):
        fr, de = m.group(1), m.group(2)
        return {'fr': fr, 'de': de, 'bo': fr + ' / ' + de}[lang]
    s = re.sub(r'\{([^{}|]*)\|([^{}]*)\}', pair, s)
    s = re.sub(r'\{([^{}|]*)\}', r'\1', s)  # French only, no German pair
    s = re.sub(r'_([^_]+)_', '\x02\\1\x03', s)
    return s

SENSE = re.compile(r'(?:^|(?<=[;\s]))(\d+[a-z]?)\)\s')

BOOKS = ('Mt', 'Mk', 'Lk', 'Jh')
def refkeys(txt, book=None):
    """[(book,ch,v)], last book"""
    keys = []
    for m in re.finditer(r'\b(Mt|Mk|Lk|Jh)\b|(?<![\d,])(\d+),(\d+[a-dEM]*(?:\.\d+[a-dEM]*)*)', txt):
        if m.group(1): book = m.group(1); continue
        if not book: continue
        for v in m.group(3).split('.'):
            vv = re.match(r'\d+', v)
            if vv: keys.append((book, int(m.group(2)), int(vv.group(0)), v))
    return keys, book

def topsplit(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch in '(«[': depth += 1
        elif ch in ')»]': depth = max(0, depth - 1)
        if ch == ';' and depth == 0: out.append(cur); cur = ''
        else: cur += ch
    if cur.strip(): out.append(cur)
    return out

def allocate(forms, refmap, default):
    """split untagged forms into chunks and assign each to a sense by its references"""
    chunks = []
    for seg in topsplit(forms):
        bare = re.sub(r'\b(?:Mt|Mk|Lk|Jh)\b|[\d,.a-dEM\s]', '', seg)
        if chunks and not bare: chunks[-1] += ';' + seg
        else: chunks.append(seg)
    res, book = [], None
    for c in chunks:
        keys, book2 = refkeys(c, book)
        senses = [refmap.get(k[:3], default) for k in keys] or [default]
        if len(set(senses)) == 1:
            res.append((senses[0], c.strip()))
        else:
            m = re.search(r'\b(?:Mt|Mk|Lk|Jh)\b|(?<![\d,])\d+,\d', c)
            prefix = c[:m.start()].strip() if m else c.strip()
            groups = {}
            for k, sn in zip(keys, senses):
                groups.setdefault(sn, []).append(k)
            for sn, ks in groups.items():
                parts_, lastb, lastc = [], None, None
                for b_, c_, v_, raw in ks:
                    if b_ == lastb and c_ == lastc: parts_[-1] += '.' + raw
                    elif b_ == lastb: parts_.append('; %d,%s' % (c_, raw))
                    else: parts_.append(' %s %d,%s' % (b_, c_, raw))
                    lastb, lastc = b_, c_
                refs = ''.join(parts_).strip()
                res.append((sn, (prefix + ' ' + refs).strip()))
        book = book2
    return res

def regroup(lines):
    if any(re.match(r'G#[^ ]*\{', l) for l in lines):
        refmap, default, out = {}, None, []
        for l in lines:
            m = re.match(r'G#([^ {*]+)(\*)?(?:\{([^}]*)\})? (.*)', l)
            if m:
                tag = m.group(1)
                if m.group(2): default = tag
                if m.group(3):
                    for k in refkeys(m.group(3))[0]: refmap[k[:3]] = tag
                out.append('G#' + tag + ' ' + m.group(4))
            elif l.startswith('F ') and ' | ' in l and not SENSE.search(l.split(' | ', 1)[1]):
                lab, forms = l[2:].split(' | ', 1)
                for sn, txt in allocate(forms, refmap, default):
                    out.append('F ' + lab + ' | ' + sn + ') ' + txt + ';')
            else:
                out.append(l)
        lines = out
    return regroup0(lines)

def regroup0(lines):
    """G#n lines are sense headers; numbered chunks 'n) ...' in later F lines are moved under them."""
    if not any(l.startswith('G#') for l in lines): return lines
    head, order, secs, tail, cur = [], [], {}, [], None
    for l in lines:
        if l.startswith('G#'):
            tag, rest = l[2:].split(' ', 1)
            cur = tag; order.append(tag); secs[tag] = ['G ' + rest]
        elif l.startswith('F ') and any(l2.startswith('G#') for l2 in lines) and cur is not None and SENSE.search(l.split(' | ', 1)[1] if ' | ' in l else ''):
            lab, forms = l[2:].split(' | ', 1)
            parts = SENSE.split(forms)
            pre = parts[0].strip()
            if pre: tail.append('F ' + lab + ' | ' + pre)
            for i in range(1, len(parts), 2):
                t, txt = parts[i], parts[i+1].strip()
                key = t if t in secs else t.rstrip('abcdefgh')
                if key not in secs: secs.setdefault(key, []); order.append(key) if key not in order else None
                secs[key].append('F ' + lab + ' | ' + txt)
        elif cur is None: head.append(l)
        elif l.startswith('F '): secs[cur].append(l)
        else: secs[cur].append(l)
    out = head[:]
    for t in order: out += secs[t]
    return out + tail

GK = '\u0370-\u03FF\u1F00-\u1FFF'
REFS = r'(?:(?:Mt|Mk|Lk|Jh)\b|\d|ua\.?|uam\.?|\[D\]|[ ,.;a-dEM])+'
def greek_lines(t):
    """gloss, GREEK.  -> gloss.\nGREEK ;  GREEK: refs; GREEK: refs -> one per line, refs grey (\x0b..\x0c)"""
    G = '[' + GK + ']'
    NUM = r'\d(?:[\d,.a-dEM]*[\da-dEM])?(?![\da-dEM]|[.,][\da-d])'
    BR = r'(?:Mt|Mk|Lk|Jh) ' + NUM
    RF = r'(?:nur )?' + BR + r'(?:;? (?:' + BR + r'|' + NUM + r'))*(?: uam?\.)?'
    RFS = RF + r'(?!:)'
    ST = r'(?:^|(?<=[;,] )|(?<=[^.]\. ))'
    GT = r'(?:(?:ὁ|ἡ|τὸ|τὰ|οἱ|αἱ) )?' + G + '[' + GK + r' \-/]*?' + G + '|' + G
    # Künzle's 'refs: GREEK' -> 'GREEK: refs'
    t = re.sub(ST + r'(' + RF + r'): (' + GT + r')(?=;|\.(?!\.)|$| \x27|,(?! ?' + G + r'))', lambda m: m.group(2) + ': ' + m.group(1), t)
    sp = re.compile(ST + r'((?:' + GT + r'): ' + RFS + r')')
    if sp.search(t):
        parts = sp.split(t)
        out = []
        for i, ptx in enumerate(parts):
            if i % 2 == 1:
                g, r = ptx.split(': ', 1)
                out.append('\n' + g + ': \x0b' + r + '\x0c')
            else:
                x = ptx.strip(' ;,.') if i else ptx.rstrip(' ;,')
                out.append(('\n' + x) if (i and x) else x)
        t = ''.join(out).lstrip('\n')
        t = re.sub(r'\n+', '\n', t)
        k = t.find('\n')
        if k > 0 and t[k-1] not in '.:\x0c' and re.match(G, t[k+1:k+2] or ' '): t = t[:k] + '.' + t[k:]
    m = re.match(r'^(.*?[^ ,]), ((?:(?:ὁ|ἡ|τὸ|τὰ|οἱ|αἱ) )?[(' + GK + r'][' + GK + r' ,\-()/.]*?)(\.?)( *\[.*)?$', t)
    if m and not re.search(G, m.group(1)) and '`' not in m.group(2) and '\n' not in t:
        t = m.group(1).rstrip('.') + '.\n' + m.group(2).rstrip(' ,.') + '.' + (m.group(4) or '')
    return t

XREF = re.compile(r'^(?:\[?\s*(?:↗|cf\.?\s*`[^`]+`\s*↗)|\[↗)')

def splitdash(lines):
    """Künzle's inline bullets ' - ' in a G line -> one G line per item (top level only)."""
    out = []
    for l in lines:
        if not l.startswith('G') or ' - ' not in l:
            out.append(l); continue
        parts, d, bt, cur, i = [], 0, False, '', 0
        while i < len(l):
            c = l[i]
            if c == '`': bt = not bt
            elif not bt and c in '([{': d += 1
            elif not bt and c in ')]}': d = max(0, d - 1)
            if not bt and d == 0 and l.startswith(' - ', i) and not re.fullmatch(r'G(?:#[^ {]*(?:\{[^}]*\})?)?\s*(?:\d+[a-z]?\)\s*)?', cur):
                parts.append(cur.rstrip()); cur = 'G - '; i += 3; continue
            cur += c; i += 1
        parts.append(cur)
        out += parts
    return out

def build(block):
    lines = block.strip('\n').split('\n')
    lines = lines[:1] + regroup(splitdash(lines[1:]))
    merged = []
    for l in lines:
        if merged and l.startswith('F ') and merged[-1].startswith('F ') and ' | ' in l and ' | ' in merged[-1] \
                and l.split(' | ', 1)[0] == merged[-1].split(' | ', 1)[0]:
            merged[-1] = merged[-1].rstrip().rstrip(';') + '; ' + l.split(' | ', 1)[1]
        else:
            merged.append(l)
    lines = merged
    body_ = lines[1:]
    if any(l[:1] in 'HF' for l in body_):
        xr = [l for l in body_ if l.startswith('G ') and XREF.match(l[2:].strip())]
        lines = lines[:1] + [l for l in body_ if l not in xr] + xr
    hw_t, page = [x.strip() for x in lines[0][1:].split('|')]
    hw = auto(hw_t)
    has_pair = any('{' in l and '|' in l for l in lines[1:] if l[:1] == 'G')
    res = {}
    for lang in ('fr', 'de', 'bo'):
        out = []
        for l in lines[1:]:
            t, body = l[:1], l[2:]
            if t == 'H': out.append(auto(body))
            elif t == 'G': out.append(greek_lines(gline(body, lang)))
            elif t == 'F':
                lab, forms = body.split(' | ', 1)
                lab = re.sub(r'~([^~]+)~', ns, lab).replace('«', '').replace('»', '')
                lab = re.sub(r"\[(ē|ēr|ēn|ein|en|em|es|ēk'|ic'ē|kayr|ēi)\]", lambda m: '[' + tr(m.group(1)) + ']', lab.strip())
                out.append('\x04\u2060\x02' + lab + ':\x03 ' + auto(forms.strip()) + '\x05')
            elif t == '#' or not l.strip(): continue
            else: raise ValueError('bad line: ' + l)
        out.append('\n\x0bp. ' + page + '\x0c')
        res[lang] = '\n'.join(out)
    if has_pair:
        return [hw, res['fr'], None, {'pair': ['Fr', 'De'], 'de': res['de'], 'bo': res['bo']}]
    return [hw, res['fr']]

def main(files, dry=False):
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = os.path.join(root, 'data', 'kun.json')
    d = json.load(open(path, encoding='utf-8'))
    new = []
    for f in files:
        txt = open(f, encoding='utf-8').read()
        for b in re.split(r'\n\s*\n(?==)', '\n' + txt):
            if b.strip(): new.append(build(b.strip()))
    if dry:
        for e in new: print(e[0]); print(e[1]); print('DE:', e[3]['de'] if len(e) > 2 else '-'); print('----')
        return
    # hw + first page: a changed page range (e.g. '683–' -> '683–684') replaces the old entry
    key = lambda e: (e[0], re.search(r'\x0bp\. (\d*)', e[1]).group(1))
    keys = {key(e) for e in new}
    ents = [e for e in d['entries'] if key(e) not in keys] + new
    d['entries'] = ents
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, separators=(',', ':'))
    print(len(new), 'entries merged; total', len(ents))

if __name__ == '__main__':
    a = sys.argv[1:]
    dry = '-n' in a
    main([x for x in a if x != '-n'], dry)
