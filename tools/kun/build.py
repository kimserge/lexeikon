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

PROT = re.compile(r"«(.*?)»|~([^~]+)~|(\[[a-z]{0,2}zu\])|\b((?:Mt|Mk|Lk|Jh)\.?)(?=[\s\d])|"
                  r"(\d[\d,.\-–]*[a-d]?(?:[EM]|mg)*(?:\.\d+[a-d]?(?:[EM]|mg)*)*(?:\.[a-d])*)|\b([MED])(?=\s*[:\]/)])|(\bsec\.m\.)")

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
    s = re.sub(r'_([^_]+)_', '\x02\\1\x03', s)
    return s

def build(block):
    lines = block.strip('\n').split('\n')
    hw_t, page = [x.strip() for x in lines[0][1:].split('|')]
    hw = auto(hw_t)
    has_pair = any('{' in l and '|' in l for l in lines[1:] if l[:1] == 'G')
    res = {}
    for lang in ('fr', 'de', 'bo'):
        out = []
        for l in lines[1:]:
            t, body = l[:1], l[2:]
            if t == 'H': out.append(auto(body))
            elif t == 'G': out.append(gline(body, lang))
            elif t == 'F':
                lab, forms = body.split(' | ', 1)
                out.append('\x04\u2060\x02' + lab.strip() + ':\x03 ' + auto(forms.strip()) + '\x05')
            elif t == '#' or not l.strip(): continue
            else: raise ValueError('bad line: ' + l)
        out.append('\x0bp. ' + page + '\x0c')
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
    key = lambda e: (e[0], re.search(r'\x0bp\. ([^\x0c]+)', e[1]).group(1))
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
