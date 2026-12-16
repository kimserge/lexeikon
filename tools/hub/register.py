"""Hübschmann's Wortregister, I. Armenisch (PDF pp. 547–579): transliterated words with pages.
Read from both the archive.org layer (ocr0) and the script-model pass (ocr2)."""
import re, os

TOK = re.compile(r"((?:[A-Za-zÀ-ɏḀ-ỿʻʼ‘’'əƏ\-]+[ \(\)?]{0,3}){1,3}?)\s*(\d{1,3}(?:\s?,\s?\d{1,3})*)")


def parse(src):
    R = []
    for d in ('ocr0', 'ocr2'):
        for p in range(547, 580):
            f = os.path.join(src, d, 'p%04d.txt' % p)
            if not os.path.exists(f): continue
            t = open(f, encoding='utf-8').read()
            if p == 579: t = t.split('II.')[0]
            for m in TOK.finditer(t):
                parts = m.group(1).strip(' (?)-').split()
                w = parts[-1] if parts else ''
                w = w.strip("()?.,'’‘")
                pages = [int(x) for x in re.findall(r'\d+', m.group(2)) if 9 <= int(x) <= 552]
                if len(w) >= 2 and pages and re.search(r'[a-zəłšžčǰṙēō]', w):
                    R.append((w, pages, d))
    return R


if __name__ == '__main__':
    R = parse(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))
    print(len(R)); print(R[:40]); print(R[3000:3030])
