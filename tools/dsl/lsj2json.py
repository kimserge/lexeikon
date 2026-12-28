#!/usr/bin/env python3
"""LSJ (Liddell–Scott–Jones, DSL from Lingvo, text of Perseus) -> LexEikôn JSON.

    python3 tools/dsl/lsj2json.py lsj.dsl lsj.json      # then: gzip -9 lsj.json -> collexeikon/lexeikon/lsj.json.gz

Markup: \\x0b…\\x0c author and work references, \\x04…\\x05 Greek examples, the rest is plain text.
"""
import json, re, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from dsl2json import read, head_clean

def clean(s):
    s = s.replace('\\[', '\ue100').replace('\\]', '\ue101')
    s = re.sub(r'\[c greenyellow\].*?\[/c\]\s*', '', s)                       # [dialect], [tense]… technical labels
    s = re.sub(r'\[c (?:dark)?gray\](.*?)\[/c\]', lambda m: '\x0b' + m.group(1) + '\x0c', s)
    s = s.replace('[ex]', '\x04').replace('[/ex]', '\x05')
    s = re.sub(r'\[/?[a-z!*]+[^\]]*\]', '', s)
    s = s.replace('\ue100', '[').replace('\ue101', ']')
    s = re.sub(r'\x0c(\s*)\x0b', r'\1', s)
    s = re.sub(r'\x0b([^\x0c]*)\x05([^\x0c]*)\x0c', '\x0b\\1\\2\x0c\x05', s)   # keep spans properly nested
    return re.sub(r'[ \t]+', ' ', s).strip()

def convert(text):
    out, head, body = [], None, []
    def flush():
        if head and body:
            lines = [l for l in (clean(b) for b in body) if l]
            lines = [l if l.count('\x0b') == l.count('\x0c') and l.count('\x04') == l.count('\x05') else re.sub(r'[\x04\x05\x0b\x0c]', '', l) for l in lines]
            if lines:
                out.append([head_clean(head), '\n'.join(lines)])
    for line in text.splitlines():
        if line.startswith('#') or not line.strip():
            continue
        if line[0] in '\t ':
            body.append(line)
        else:
            if body:
                flush(); body = []
            head = line.strip()
    flush()
    return out

if __name__ == '__main__':
    ent = convert(read(sys.argv[1]))
    json.dump({'id': 'b-lsj', 'name': 'Liddell–Scott–Jones, A Greek-English Lexicon', 'lang': 'grc', 'entries': ent},
              open(sys.argv[2], 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print(len(ent), 'entries')
