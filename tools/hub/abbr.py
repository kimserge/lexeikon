"""Hübschmann's list of abbreviations (Vorbemerkungen B, PDF pp. 27–32) -> {abbr: expansion}"""
import re, os, json

def parse(ocrdir):
    lines = []
    for p in range(27, 33):
        f = os.path.join(ocrdir, 'p%04d.txt' % p)
        if os.path.exists(f):
            lines += [l.strip() for l in open(f, encoding='utf-8').read().split('\n')[1:]]
    SPL = re.compile(r'(?:(?<=Jhd\.)|(?<=\d{4}\.)|(?<=\)\.)|(?<=hrh\.))\s+(?=(?:[A-ZÄÖÜ][\w‘’$.]{0,12}(?:\s?[A-Za-z][\w.]{0,10}){0,2})\s?(?:==|=|—|–|--)\s)')
    L2 = []
    for l in lines:
        L2 += SPL.split(l)
    A, cur = {}, None
    for l in L2:
        if not l: continue
        m = re.match(r"^[.\s]*([A-ZÄÖÜa-z][^=—–]{0,28}?)\s?(?:==|=|—|–|--)\s*(.+)$", l)
        if m and re.search(r'[A-Za-z]', m.group(1)) and len(m.group(1)) <= 28:
            cur = m.group(1).strip(' .,') + ('.' if m.group(1).strip().endswith('.') else '')
            A[cur] = m.group(2).strip()
        elif cur:
            A[cur] = re.sub(r'(\w)-$', r'\1', A[cur]) + ('' if A[cur].endswith('-') else ' ') + l
    if 'Min.' in A and 'Gl.' in A:
        A['Min.'] = re.sub(r'\s*Min\.$', '', A['Min.']); A['Min. Gl.'] = A.pop('Gl.')
    for k in list(A):
        A[k] = re.sub(r'\s+(?:[A-Z][a-z]{0,5}\.\s?){1,2}$', '', A[k]) if re.search(r'Jhd\.|\d{4}\.', A[k][:-8]) else A[k]
        A[k] = re.sub(r'(\w)- (\w)', r'\1\2', A[k]).replace('—', '–')
    return A

if __name__ == '__main__':
    A = parse(os.path.join(os.path.dirname(__file__), 'src', 'ocr1'))
    print(len(A)); [print(k, '=', v) for k, v in list(A.items())[:200]]
