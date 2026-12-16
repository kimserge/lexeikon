#!/usr/bin/env python3
"""Second reading of single words from crops of the scan, after merge.py:
the word after 'gr.' is re-read with the Greek model, after 'hebr.' / 'syr.' with the Hebrew
model (Hübschmann prints Syriac in Hebrew letters), when the merged text has no such letters
there. Word boxes: tesseract TSV (deu) of each PDF page; the n-th 'gr.' of the TSV is the n-th
'gr.' of the page text. Writes corrections into src/ocr and a log src/crops.json.
usage: python3 crops.py TSVDIR PDF"""
import csv, json, os, re, subprocess, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GRK = re.compile(r'[Ͱ-Ͽἀ-῿]')
HEB = re.compile(r'[֐-׿]')
LAB = {'gr.': ('grc', GRK), 'hebr.': ('heb', HEB), 'syr.': ('heb', HEB)}


def main(tsvdir, pdf):
    env = dict(os.environ, TESSDATA_PREFIX='/tmp/td', OMP_THREAD_LIMIT='1')
    log = {}
    tmp = '/tmp/hubcrops'; os.makedirs(tmp, exist_ok=True)
    for f in sorted(os.listdir(os.path.join(HERE, 'src', 'ocr'))):
        p = int(re.search(r'\d+', f).group(0))
        tsv = os.path.join(tsvdir, 'p%04d.tsv' % p)
        if not os.path.exists(tsv): continue
        txt = open(os.path.join(HERE, 'src', 'ocr', f), encoding='utf-8').read()
        toks = list(re.finditer(r'\S+', txt))
        need = []
        cnt = {}
        for i, m in enumerate(toks[:-1]):
            lab = m.group(0).strip('(=,;')
            if lab in LAB:
                cnt[lab] = cnt.get(lab, 0) + 1
                nx = toks[i + 1]
                if not LAB[lab][1].search(nx.group(0)):
                    need.append((lab, cnt[lab], nx))
        if not need: continue
        rows = [r for r in csv.DictReader(open(tsv), delimiter='\t', quoting=csv.QUOTE_NONE) if r['level'] == '5']
        W = int(open(tsv.replace('.tsv', '.size')).read().split()[0])
        occ = {}
        pos = {}
        for k, r in enumerate(rows[:-1]):
            lab = r['text'].strip('(=,;')
            if lab in LAB:
                occ[lab] = occ.get(lab, 0) + 1
                pos[(lab, occ[lab])] = rows[k + 1]
        im = None
        edits = []
        for lab, n, nx in need:
            r = pos.get((lab, n))
            if not r: continue
            if im is None:
                subprocess.run(['pdftoppm', '-f', str(p), '-l', str(p), '-r', '600', '-gray', '-png', pdf, tmp + '/pg'], check=True)
                g = [x for x in os.listdir(tmp) if x.startswith('pg')][0]
                im = Image.open(os.path.join(tmp, g)); sc = im.size[0] / W; os.remove(os.path.join(tmp, g))
            L, T, Wd, Ht = (int(r[c]) for c in ('left', 'top', 'width', 'height'))
            c = im.crop((int((L - 4) * sc), int((T - 8) * sc), int((L + Wd + 4) * sc), int((T + Ht + 8) * sc)))
            cf = os.path.join(tmp, 'w.png'); c.save(cf)
            out = subprocess.run(['tesseract', cf, '-', '-l', LAB[lab][0], '--psm', '8'], capture_output=True, text=True, env=env).stdout.strip()
            out = out.strip('.,:;')
            w0 = nx.group(0)
            if len(LAB[lab][1].findall(out)) >= 2 and not re.search(r'[A-Za-z0-9]', out):
                if re.match(r'^[A-ZÄÖÜ][\w.]*\.[,;:)]?$', w0):          # a source (gr. Ag., Lw.): keep
                    continue
                if re.match(r"^[a-zāēīōūəšžčǰṙłʻʼ'’‘\-]{2,}[,;:.]?$", w0, re.I) and re.search(r'[aeiouāēīōūə]', w0):
                    edits.append((nx.start(), nx.start(), out + ' '))     # transliteration follows: insert
                else:
                    edits.append((nx.start(), nx.end(), out))
                log['%d:%s%d' % (p, lab, n)] = [w0, out]
        for a, b, w in sorted(edits, reverse=True):
            txt = txt[:a] + w + txt[b:]
        if edits:
            open(os.path.join(HERE, 'src', 'ocr', f), 'w', encoding='utf-8').write(txt)
    json.dump(log, open(os.path.join(HERE, 'src', 'crops.json'), 'w'), ensure_ascii=False, indent=0)
    print(len(log), 'words re-read')


if __name__ == '__main__':
    main(*sys.argv[1:3])
