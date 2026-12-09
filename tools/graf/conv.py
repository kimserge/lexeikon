"""Graf: graf_work/pNNN.txt -> entries [hw, text] with page markers and scan segments (prefix f)"""
import re, sys, json, glob, os
sys.path.insert(0, '/home/claude/graf_tools')
from seg import page
W = '/home/claude/graf_work'
HAR = re.compile(r'[ً-ْٰ]')

def inline(s):
    s = re.sub(r'⟦([^⟧⇐]*)⇐([^⟧]*)⟧', '\ue060\\1\ue061 \ue062corr. Lê\ue066\\2\ue067\ue063', s)   # ⟦corrected⇐printed⟧
    s = re.sub(r'\{([^}]*)\}', '\x02\\1\x03', s)
    s = re.sub(r'\[\[(.*?)\]\]', lambda m: '\x0b(' + m.group(1).rstrip('.') + ')\x0c', s)
    return s

def example(a, b):
    lab = ''
    m = re.match(r'^((?:\{[^}]*\}\s*)+)(.*)$', a)
    if m:
        lab, a = m.group(1), m.group(2)
    fn = ''
    m = re.match(r'^(.*?)\s*((?:\[\[.*?\]\]\s*)+)$', a)
    if m:
        a, fn = m.group(1), ' ' + m.group(2).strip()
    return '\x04' + inline(lab) + '\x06' + inline(a.strip()) + '\x07' + inline(fn) + ' ' + inline(b) + '\x05'

def load(pages):
    E = []
    for P in pages:
        f = f'{W}/p{P:03d}.txt'
        for ln in open(f, encoding='utf-8').read().split('\n'):
            if not ln.strip():
                continue
            if ln.startswith('+ '):
                x = E[-1]['lines'][-1]
                def j(a, b):
                    a = a.rstrip()
                    return a[:-1] + b if a.endswith('-') and b[:1].islower() else a + ' ' + b
                E[-1]['lines'][-1] = (x[0], x[1], j(x[2], ln[2:].strip())) if isinstance(x, tuple) else j(x, ln[2:].strip())
                E[-1]['pages'].add(P)
                E[-1]['cont'].add(P)
            elif ln.startswith('> '):
                a, _, b = ln[2:].partition(' | ')
                E[-1]['lines'].append(('ex', a.strip(), b.strip()))
                if P not in E[-1]['pages']:
                    E[-1]['pages'].add(P); E[-1]['cont'].add(P)
            else:
                hw, _, body = ln.partition('\t')
                body = re.sub(r'^,\s*', '', body.strip())
                E.append({'hw': hw.strip(), 'lines': [body] if body else [], 'pages': {P}, 'cont': set(), 'start': P})
    return E

def scan(E, pages):
    segs = {}
    for P in pages:
        text, notes, Wd, H = page(P)
        starts = [l for l in text if l['start']]
        on = [e for e in E if e['start'] == P]
        if len(starts) < len(on):
            print(f'!! p.{P}: {len(starts)} start lines, {len(on)} entries', file=sys.stderr)
        x0 = min(l['x0'] for l in text) - 10; x1 = max(l['x1'] for l in text) + 10
        bottom = text[-1]['y1'] + 8
        if len(starts) > len(on):      # footnotes taken for entries: they are at the bottom
            bottom = starts[len(on)]['y0'] - 8
            starts = starts[:len(on)]
        ys = [l['y0'] - 8 for l in starts] + [bottom]
        k = lambda v: round(v * 1000 / Wd)
        # continuation from previous page
        cont = [e for e in E if P in e['cont']]
        if cont and starts and text[0]['y0'] < starts[0]['y0']:
            segs.setdefault(id(cont[-1]), []).append(f'f{P:03d}:{k(x0)},{k(text[0]["y0"]-8)},{k(x1)},{k(starts[0]["y0"]-8)}')
        for i, e in enumerate(on[:len(starts)]):
            segs.setdefault(id(e), []).append(f'f{P:03d}:{k(x0)},{k(ys[i])},{k(x1)},{k(ys[i+1])}')
    return segs

def build(pages):
    E = load(pages)
    S = scan(E, pages)
    out = []
    for e in E:
        L = []
        for l in e['lines']:
            L.append(example(l[1], l[2]) if isinstance(l, tuple) else inline(l))
        hw = HAR.sub('', e['hw'])
        if hw != e['hw']:      # vocalized headword of the book at the head of the card
            if L and not isinstance(e['lines'][0], tuple):
                L[0] = e['hw'] + ' ' + L[0]
            else:
                L.insert(0, e['hw'])
        ps = sorted(e['pages'])
        pg = f'p. {ps[0]}' + (f'–{ps[-1]}' if len(ps) > 1 else '')
        txt = '\n'.join(L) + f'\n\x0b{pg}\x0c' + ('\x12' + ';'.join(S.get(id(e), [])) + '\x13' if S.get(id(e)) else '')
        out.append([hw, txt])
    return out

if __name__ == '__main__':
    a, b = int(sys.argv[1]), int(sys.argv[2])
    out = build(list(range(a, b + 1)))
    for e in out[:3] + out[-2:]:
        print(repr(e))
    print(len(out))
