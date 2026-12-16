#!/usr/bin/env python3
"""Parse fresh Tesseract OCR of Hübschmann, Armenische Grammatik I (1897).
Input: directory of pNNNN.txt (PDF page numbers). Output JSON entries with
Armenian script form, transliteration, gloss, source equation, printed page.
Usage: python3 hubparse2.py OCRDIR out.json"""
import re, json, sys, os, glob
from collections import Counter

SECS = [  # (key, label, header regex marking the section's running head)
    ('PN', 'Persische Namen', r'Persische\s+Namen'),
    ('PW', 'Persische Wörter', r'Persische\s+W[öo]rter'),
    ('NA', 'Neupersische und arabische Wörter', r'Neupersische'),
    ('SN', 'Syrische Namen', r'Syrische\s+Namen'),
    ('SW', 'Syrische Wörter', r'Syrische\s+W[öo]rter'),
    ('GN', 'Griechische Namen', r'Griechische\s+Namen'),
    ('GW', 'Griechische Wörter', r'Griechische,?\s+W[öo]rter'),
    ('FR', 'Französische Wörter', r'Franz[öo]sische'),
    ('UN', 'Lehnwörter unsicherer Herkunft', r'unsicherer\s+Herkunft'),
    ('EA', 'Echtarmenische Wörter', r'Echtarmeni'),
    ('NT', 'Nachträge', r'^\W*\d*\W*Nachtr[äa]ge'),
    ('WR', 'Wortregister', r'Wortregister'),
]
SRC = {'PN': 'pers', 'PW': 'pers', 'NA': 'npers/arab', 'SN': 'syr', 'SW': 'syr', 'GN': 'gr',
       'GW': 'gr', 'FR': 'fr', 'UN': '?', 'EA': 'arm', 'NT': '', 'WR': ''}
ARM = re.compile(r'[Ա-֏]')
START = re.compile(r'^[\[(]?\s*(\d{1,3})\s*[.,]\s+(.*)$')
PAGE = re.compile(r'^\D{0,3}(\d{1,3})\b|\b(\d{1,3})\s*\W{0,3}$')

def main(d, out):
    files = sorted(glob.glob(os.path.join(d, 'p*.txt')))
    sec = None; ents = []; cur = None; expect = {}
    for f in files:
        pdfp = int(re.search(r'p(\d+)', os.path.basename(f)).group(1))
        lines = open(f, encoding='utf-8').read().split('\n')
        head = next((l for l in lines if l.strip()), '')
        page = None
        for k, lab, rx in SECS:
            if re.search(rx, head):
                if sec != k:
                    sec = k
                    if cur: ents.append(cur); cur = None
                nums = [int(x) for x in re.findall(r'\d{1,3}', head) if 9 <= int(x) <= 560]
                if nums: page = max(nums)
                break
        if sec in (None, 'NT', 'WR'):
            continue
        body = lines[1:] if re.search(r'Abschnitt|Theil', head) else lines
        foot = False
        for l in body:
            s = l.strip()
            if not s: continue
            if re.match(r'^[*]?\d{1,2}\)\s', s) and not START.match(s):
                foot = True              # footnotes run to the end of the page
            if foot: continue
            m = START.match(s)
            if m:
                n = int(m.group(1)); ex = expect.get(sec, 1)
                arm = ARM.search(m.group(2)[:30])
                ok = (ex <= n <= ex + 8 and (arm or n == ex)) or (arm and ex - 2 <= n <= ex + 400)
                if ok:
                    if cur: ents.append(cur)
                    nn = n if n <= ex + 8 else ex   # far jump = misread number
                    cur = dict(sec=sec, src=SRC[sec], n=nn, n_ocr=n, pdf_page=pdfp, page=page, raw=m.group(2))
                    expect[sec] = max(ex, nn + 1)
                    continue
            if cur is not None and cur['sec'] == sec:
                cur['raw'] += '\n' + s
    if cur: ents.append(cur)
    # numbers: the OCR number wins when the next article confirms it (n+1..n+3);
    # otherwise (a misread like 280 for 250) count on from the previous article
    for i, e in enumerate(ents):
        if e['n'] == e['n_ocr']: continue
        nx = ents[i + 1] if i + 1 < len(ents) else None
        if nx and nx['sec'] == e['sec'] and 1 <= nx['n_ocr'] - e['n_ocr'] <= 3:
            e['n'] = e['n_ocr']
    for i in range(1, len(ents)):
        a, b = ents[i - 1], ents[i]
        if a['sec'] == b['sec'] and b['n'] <= a['n'] and b['n'] != b['n_ocr']:
            b['n'] = a['n'] + 1
    for e in ents:
        raw = e['raw']; flat = ' '.join(raw.split())
        toks = flat.split()
        e['arm'] = ''; e['tr'] = ''
        for j, t in enumerate(toks[:4]):
            if ARM.search(t):
                e['arm'] = re.sub(r'[^Ա-֏\-]', '', t)
                if j + 1 < len(toks):
                    e['tr'] = toks[j + 1].strip(',;:')
                break
        q = re.search(r"[\"'‘“„]([^\"'’”‘“]{2,80})[\"'’”]", flat)
        e['gloss'] = q.group(1).strip() if q else ''
        m = re.search(r'=+\s*(syr|phl|pers|np|gr|arab|ap|zd|skr|lat)\.\s+(.{0,120})', flat)
        e['eq'] = (m.group(1) + '. ' + m.group(2)) if m else ''
        e['raw'] = flat
    json.dump(ents, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(dict(Counter(e['sec'] for e in ents)), len(ents),
          'with Armenian script', sum(1 for e in ents if e['arm']))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
