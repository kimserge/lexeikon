#!/usr/bin/env python3
"""Künzle, Das altarmenische Evangelium I (1984): transliterated page sources -> Armenian script.

Source src/pNNNN.txt (NNNN = book page; PDF page = NNNN + 137):
  = <page> | <running head, e.g. Mt 23,17-29>
  [h]  heading lines (kept literally)
  [a] / [b]  left / right column, one manuscript line per source line, as printed
  [app] apparatus (variants), free text
  [p]  prose paragraphs (colophons), one per line; '> ' indents (quoted manuscript text)
Notation (as typed by Künzle, Hübschmann–Meillet with aw/ow):
  ^1 ^{ov}  superscript        ~TR~  nomen sacrum (overline)
  _  at line end: word continues on next line   {ov} ligature (underlined in E)
  ·  raised point   .  low point   :  :.  end marks   ?  question sign over the preceding letter
  á é ḗ í ó ú  accent over the vowel   è grave      ï ë(=ē̈) ö  trema
  <9Rb>  folio      |…|  non-Armenian text kept literally (apparatus labels: om., sec. m., …)
"""
import re, sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'kun'))
from build import tr as _tr

TREMA = {'ï': 'i', 'ë': 'ē', 'ö': 'o', 'Ï': 'I', 'Ë': 'Ē', 'Ö': 'O'}
GRAVE = {'è': 'e', 'à': 'a', 'ò': 'o', 'ì': 'i'}


def tr(s):
    # trema letters -> base letter + combining diaeresis; question sign -> ՞ after the letter
    out = []
    for ch in s:
        if ch in TREMA:
            out.append(_tr(TREMA[ch]) + '̈')
        elif ch in GRAVE:
            out.append(_tr(GRAVE[ch]) + '̀')
        else:
            out.append(ch)
    s = ''.join(out).replace('·', '\x07')
    s = _tr(s)
    s = re.sub(r'(?<=\S)\?', '՞', s)          # question sign over the preceding letter; a lone ? is an editor's doubt
    return s.replace('\x07', '·')


PROT = re.compile(r"\|([^|]*)\||<[^<>]*>|~([^~]+)~(´?)|\[[a-z]{0,3}zu\]|\^(\d+|\{[^}]*\})|\{([^}]*)\}|(?<!\S)\d+(?=\s)|\d+,\d+:|\d+:")
SUP = str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')


def ns(t):
    return ''.join(c + '̅' for c in tr(t).upper())


def arm(s, app=False):
    out, pos = [], 0
    for m in PROT.finditer(s):
        out.append(tr(s[pos:m.start()]))
        g = m.group(0)
        if m.group(1) is not None:
            out.append('\x01' + m.group(1) + '\x02')          # literal (italic in layout)
        elif m.group(2) is not None:
            out.append(ns(m.group(2)) + ('՛' if m.group(3) else ''))
        elif m.group(4) is not None:
            v = m.group(4)
            out.append(v.translate(SUP) if v.isdigit() else '\x03' + tr(v[1:-1]) + '\x04')   # \x03..\x04 superscript
        elif m.group(5) is not None:
            out.append('\x05' + tr(m.group(5)) + '\x06')    # ligature
        else:
            out.append(g)
        pos = m.end()
    out.append(tr(s[pos:]))
    r = ''.join(out)
    def colon(t):
        return t.replace(':.', '։.').replace(':', '։') if not app else re.sub(r'(?<![\d\s]):(?!\d)', '։', t)
    # literal (non-Armenian) segments keep their Latin colons
    return ''.join(seg if seg.startswith('\x01') else colon(seg) for seg in re.split(r'(\x01[^\x02]*\x02)', r))


def parse(path):
    P = {'cols': {}, 'h': [], 'p': [], 'app': '', 'apps': []}
    sec = None
    for ln in open(path, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if not ln.strip() or ln.startswith('#'):
            continue
        if ln.startswith('= '):
            p, _, head = ln[2:].partition('|')
            P['page'], P['head'] = p.strip(), head.strip()
            continue
        m = re.match(r'\[(h|p|a|b|app)\]\s*$', ln)
        if m:
            sec = m.group(1)
            if sec in 'ab':
                P['cols'][sec] = []
            continue
        if sec == 'h':
            P['h'].append(ln.strip())
        elif sec == 'p':
            P['p'].append(ln.strip())             # prose paragraph (colophons); '> ' = indented quotation
        elif sec in ('a', 'b'):
            P['cols'][sec].append(ln.strip())
        elif sec == 'app':
            P['app'] += (' ' if P['app'] else '') + ln.strip()
            P['apps'].append(ln.strip())          # each source line = one apparatus paragraph (new chapter etc.)
    return P


def line_arm(l):
    if l.startswith('@@'):                    # subscription / colophon line set off by rules
        return '@@', arm(l[2:].strip())
    if l.startswith('@'):
        return '@', l[1:].strip()
    m = re.match(r'(\[\d+(?:\^\d+)?\](?:\s+\d+)?|\d+(?:-\d+)?[ab]?(?:\^\d+)?)\s+(.*)', l)
    v, rest = (m.group(1), m.group(2)) if m else ('', l)
    v = re.sub(r'\^(\d)', lambda x: '⁰¹²³⁴⁵⁶⁷⁸⁹'[int(x.group(1))], v)
    t = arm(rest)
    t = re.sub(r'_$', '֊', t)
    return v, t


def page_arm(P):
    return {'page': P['page'], 'head': P['head'], 'h': P['h'],
            'p': [(l.startswith('> '), arm(l[2:] if l.startswith('> ') else l, True)) for l in P['p']],
            'cols': {k: [line_arm(l) for l in v] for k, v in P['cols'].items()},
            'app': arm(P['app'], True).replace('_', ''),
            'apps': [arm(a, True).replace('_', '') for a in P['apps']]}  # Künzle's own line-wrap in the apparatus: join


if __name__ == '__main__':
    for f in sys.argv[1:]:
        A = page_arm(parse(f))
        vis = lambda s: s.replace('\x01', '‹').replace('\x02', '›').replace('\x03', '⁽').replace('\x04', '⁾').replace('\x05', '͟').replace('\x06', '')
        print('== p.', A['page'], A['head'])
        for k in A['cols']:
            print('[' + k + ']')
            for v, t in A['cols'][k]:
                print('%3s  %s' % (v, vis(t)))
        print('[app]', vis(A['app']))
