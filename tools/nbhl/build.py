#!/usr/bin/env python3
"""ՆԲՀԼ — Nor Baṙgirk' Haykazean Lezui (Venice 1836–1837), ABBYY Lingvo DSL by Promemo (v1.0, 2007)
-> LexEikôn dictionary b-nbhl (JSON) and OntoLex RDF (Turtle).

The dictionary is shown only to signed-in users: the outputs are NOT written into this public repository.
They go to the private repository kimserge/collexeikon (lexeikon/nbhl.json, lexeikon/nbhl.ttl) and are served
by the projects worker (GET /priv/nbhl.json, /priv/nbhl.ttl) to any signed-in user.
Only the lexicon description (no entries) is public: data/lod/nbhl.ttl.

usage: python3 tools/nbhl/build.py Hy-Hy_nor_bargirk_v1.0_v12.dsl OUTDIR
       (the .dsl may be UTF-16, as distributed, or UTF-8)

Card of the DSL                         LexEikôn text (control characters, see index.html formatDef0)
  HEADWORD [ 2]  {(grammar)}            headword without the homonym number; the {…} part -> grammar
  [b]II.[/b] HEADWORD                    0 II.   (homonym inside one card)
  (նկի, կաց.)   / (-)                   \x02 … \x03  (declension / grammar)
  NBH 2-0659 Chronological Sequence: …  \x02 dating \x03 and, at the end of the block, \x0b ՆԲՀԼ II, էջ 659 \x0c
  - text / ա.գ. text                    definition; leading part-of-speech labels -> \x02 … \x03
  *example. Source:                     \x04 … \x05
  Տ. / Տե՛ս (եւ) WORD                    ↗ WORD (link to the entry)
"""
import json, re, sys, os, collections

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SITE = 'https://kimserge.github.io/lexeikon'
BASE = SITE + '/lod/nbhl'
CAPS = 'Ա-Ֆ'
POS = r'(?:ա\.|գ\.|ն\.|չ\.|մ\.|մջ\.|ած\.|ըն\.|հ\.|ձ\.|կր\.|յ\.|նխ\.|շ\.|դ\.|բ\.|թ\.|եւ\s)'
ROMAN = re.compile(r'^\[b\]([IVX]+\.)\[/b\]\s*(.*)$')


def read(path):
    raw = open(path, 'rb').read()
    s = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8-sig')
    return s.replace('\r', '')


def cards(s):
    out, cur = [], None
    for ln in s.split('\n'):
        if not ln.strip() or ln.startswith('#'):
            continue
        if ln[0] not in '\t ':
            cur = [ln.strip(), []]
            out.append(cur)
        elif cur:
            cur[1].append(ln.strip())
    return out


def fix_head(h, body):
    """Headword, homonym number, extra grammar, extra example line (broken cards of the DSL)."""
    extra_g, extra_x, hom = '', '', 0
    h = h.replace('\u00ff', '').strip()                       # stray ÿ (ԵՐԿԻՒՂÿ)
    m = re.match(r'^\*(.*?)([' + CAPS + r']{1,12})$', h)          # '*quotation…ԿԱ': the headword is glued at the end
    if m:
        h, extra_x = m.group(2), m.group(1).rstrip(':').strip()
    if h == '1' and any('պոռնիկ' in b for b in body):              # the one card without headword (NBH 2-0659)
        h = 'ՊՈՌՆԻԿ'
    m = re.match(r'^(.*?)\s*\{\s*\(?\s*\}?(.*?)\{?\s*\)?\s*\}\s*$', h)
    if '{' in h:
        g = re.sub(r'[{}]', '', h[h.index('{'):]).strip()
        h = h[:h.index('{')].strip()
        extra_g = g.strip('() ')
    m = re.match(r'^(.*\S)\s+(\d)$', h)
    if m:
        h, hom = m.group(1), int(m.group(2))
    return h, hom, extra_g, extra_x


def xref(t):
    return re.sub(r'(^|[\s(])(Տ\.|Տե՛ս)(\s+(?:եւ\s+|զ)?)(?=[' + CAPS + r']{2})', r'\1\2\3↗ ', t)


def pos_split(t):
    m = re.match(r'^((?:' + POS + r'\s*)+)(?=\S)', t)
    if m and len(m.group(1)) < 20:
        return m.group(1).strip(), t[m.end():]
    return '', t


def dating(meta):
    m = re.search(r'Chronological Sequence:\s*(.*)$', meta)
    if not m:
        return ''
    parts = [p.strip() for p in m.group(1).split(',') if p.strip() and p.strip() != 'Unknown date']
    return ', '.join(parts)


def pageref(meta):
    m = re.search(r'NBH \(?(\d)-0*(\d+)\)?', meta)
    return (('I' if m.group(1) == '1' else 'II'), int(m.group(2))) if m else None


def convert(h, body):
    """-> (headword, hom, text, blocks) ; blocks = [{num, gram, date, ref, defs:[(pos, text)], ex:[...]}]"""
    hw, hom, eg, ex0 = fix_head(h, body)
    lines = []
    for b in body:
        b = b.replace('[trn]', '').replace('[/trn]', '').strip()
        if b:
            lines.append(b)
    blocks, B = [], None

    def new(num=''):
        nonlocal B
        B = {'num': num, 'gram': '', 'date': '', 'ref': None, 'defs': [], 'ex': [], 'items': []}
        blocks.append(B)
    new()
    for b in lines:
        m = ROMAN.match(b)
        if m:
            if B['items'] or B['ref']:
                new(m.group(1))
            else:
                B['num'] = m.group(1)
            b = m.group(2).strip()
            if not b or b == hw or b.replace(' ', '') == hw.replace(' ', ''):
                continue
        if re.match(r'^\(.*\)$', b) and not B['items'] and not B['gram'] and not B['ref']:
            g = b[1:-1].strip()
            B['gram'] = '' if g in ('-', '') else g
            continue
        if b.startswith('NBH ') and not B['items']:
            B['ref'], B['date'] = pageref(b), dating(b)
            continue
        if b.startswith('NBH '):                      # a second NBH line without [b]II.[/b]
            new()
            B['ref'], B['date'] = pageref(b), dating(b)
            continue
        if b.startswith('*'):
            x = b[1:].strip()
            B['ex'].append(x)
            B['items'].append(('x', x))
            continue
        t = re.sub(r'^-\s*', '', b)
        p, t = pos_split(t)
        B['defs'].append((p, t))
        B['items'].append(('d', (p, t)))
    if eg:
        blocks[0]['gram'] = (eg + ('; ' + blocks[0]['gram'] if blocks[0]['gram'] else ''))
    if ex0:
        blocks[0]['ex'].insert(0, ex0)
        blocks[0]['items'].insert(0, ('x', ex0))
    out = []
    for B in blocks:
        if B['num']:
            out.append('0' + B['num'] + '')
        g = ' · '.join(x for x in (B['gram'], B['date']) if x)
        if B['gram'] or B['date']:
            out.append(('\x02' + B['gram'] + '\x03' if B['gram'] else '') + (' · ' if B['gram'] and B['date'] else '') + ('\x02' + B['date'] + '\x03' if B['date'] else ''))
        for k, v in B['items']:
            if k == 'x':
                out.append('\x04' + xref(v) + '\x05')
            else:
                p, t = v
                out.append(('\x02' + p + '\x03 ' if p else '') + xref(t))
        if B['ref']:
            out.append('\x0bՆԲՀԼ ' + B['ref'][0] + ', էջ ' + str(B['ref'][1]) + '\x0c')
    return hw, hom, '\n'.join(out), blocks


def main(src, outdir):
    C = cards(read(src))
    E, raw = [], []
    for h, body in C:
        hw, hom, text, blocks = convert(h, body)
        E.append([hw, text])
        raw.append((hw, hom, blocks))
    meta = {'id': 'b-nbhl', 'name': 'ՆԲՀԼ — Նոր բառգիրք հայկազեան լեզուի (Վենետիկ 1836–1837)', 'lang': 'hy',
            'src': 'Awetikʻean, Siwrmēlean, Awgerean, Nor Baṙgirkʻ Haykazean Lezui, Venice 1836–1837; Lingvo DSL v1.0 (Promemo, 2007)',
            'auth': True, 'entries': E}
    os.makedirs(outdir, exist_ok=True)
    json.dump(meta, open(os.path.join(outdir, 'nbhl.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(E), 'entries;', sum(len(b) for _, _, b in raw), 'blocks;',
          sum(len(B['ex']) for _, _, b in raw for B in b), 'examples')
    return raw


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
