#!/usr/bin/env python3
"""DSL (ABBYY Lingvo, UTF-16 или UTF-8) -> словарь LexEikôn (data/<key>.json).

    python3 tools/dsl/dsl2json.py in.dsl data/clu.json --id b-clu --lang grc --name "…" [--head last]

Разметка LexEikôn: \\x02…\\x03 помета, \\x02\\u2063…\\x03 курсив, \\x0b…\\x0c источник/этимология.
--head last : у карточки несколько заголовков, брать последний (у Клюнье первый — без диакритики).
"""
import argparse, json, re, sys

def read(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-16', 'utf-8-sig'):
        try:
            return raw.decode(enc)
        except UnicodeError:
            pass
    sys.exit('cannot decode ' + path)

def clean(s):
    s = s.replace('\\[', '\ue100').replace('\\]', '\ue101')
    s = re.sub(r'\[c gr[ae]y\](.*?)\[/c\]', lambda m: '\x0b' + m.group(1) + '\x0c', s)
    s = re.sub(r'\[p\](.*?)\[/p\]', lambda m: '\x02' + m.group(1) + '\x03', s)
    s = re.sub(r'\[i\](.*?)\[/i\]', lambda m: '\x02\u2063' + m.group(1) + '\x03', s)
    s = re.sub(r'\[/?(?:m\d?|trn|lang[^\]]*|c[^\]]*|b|u|ex|com|ref|sup|sub|\*|!trs|s|url)\]', '', s)
    s = s.replace('\ue100', '[').replace('\ue101', ']')
    s = re.sub(r'\x0c\s*\x0b', ' ', s)
    return re.sub(r'[ \t]+', ' ', s).strip()

def head_clean(h):
    return re.sub(r'\{([^}]*)\}', r'\1', h).replace('\\', '').strip()

def convert(text, head_pick):
    entries, heads, body = [], [], []
    def flush():
        if not heads or not body:
            return
        h = heads[-1] if head_pick == 'last' else heads[0]
        lines, pend = [], None
        for raw in body:
            num = re.fullmatch(r'\s*\[m\d?\]\[b\]([^\[]{1,6})\[/b\]\[/m\]\s*', raw)
            sub = re.fullmatch(r'\s*\[m\d?\]— \[i\](.*?)\[/i\]\[/m\]\s*', raw)
            if num:
                pend = num.group(1).strip() + ' '
                continue
            if sub:
                pend = '— \x02\u2063' + sub.group(1) + '\x03 : '
                continue
            l = clean(raw)
            if not l:
                continue
            if pend:
                l, pend = pend + l, None
            lines.append(l)
        if pend:
            lines.append(pend.strip())
        hc = head_clean(h)
        if lines and re.sub(r'\W', '', lines[0]) == re.sub(r'\W', '', hc):
            lines = lines[1:]          # первая строка лишь повторяет заголовок
        if lines:
            entries.append([hc, '\n'.join(lines)])
    for line in text.splitlines():
        if line.startswith('#') or not line.strip():
            continue
        if line[0] in '\t ':
            body.append(line)
        else:
            if body:
                flush(); heads, body = [], []
            heads.append(line.strip())
    flush()
    return entries

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--id', required=True); ap.add_argument('--lang', required=True)
    ap.add_argument('--name', required=True); ap.add_argument('--head', default='first', choices=('first', 'last'))
    a = ap.parse_args()
    ent = convert(read(a.src), a.head)
    json.dump({'id': a.id, 'name': a.name, 'lang': a.lang, 'entries': ent}, open(a.dst, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print(len(ent), 'entries ->', a.dst)
