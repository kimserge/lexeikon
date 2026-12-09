#!/usr/bin/env python3
"""Graf (© CSCO): split the whole dictionary into the open part (this repository) and the part for signed-in users
(private repository kimserge/collexeikon, folder lexeikon/, served by the Worker: GET /priv/graf.json, /priv/graf.ttl,
/priv/graf-scan/fNNN.webp — see server/projects-worker.js and privFetch/grafLoad/grafImg in index.html).

usage: python3 tools/graf/split.py FULL.json COLLEXEIKON_DIR [--open 3] [--scans DIR_WITH_fNNN.webp] [--src DIR_WITH_pNNN.txt]

Writes
  data/graf.json, data/lod/graf.ttl            articles of pp. 1–OPEN (shown without signing in)
  COLLEXEIKON/lexeikon/graf.json.gz            the whole dictionary
  COLLEXEIKON/lexeikon/graf.ttl.gz             its OntoLex RDF (tools/graf/rdf.py)
  COLLEXEIKON/lexeikon/graf-scan/fNNN.webp     page images of pp. > OPEN (moved out of data/graf-scan)
  COLLEXEIKON/lexeikon/graf-src/pNNN.txt       transcription sources of pp. > OPEN
"""
import gzip, json, os, re, shutil, subprocess, sys, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def main(a):
    full, col = a[0], os.path.join(a[1], 'lexeikon')
    upto = int(a[a.index('--open') + 1]) if '--open' in a else 3
    D = json.load(open(full, encoding='utf-8'))
    pg = lambda e: int(re.search(r'\x0bp\. (\d+)', e[1]).group(1))
    O = dict(D); O['entries'] = [e for e in D['entries'] if pg(e) <= upto]
    open(os.path.join(ROOT, 'data', 'graf.json'), 'w', encoding='utf-8').write(json.dumps(O, ensure_ascii=False, separators=(',', ':')))
    os.makedirs(os.path.join(col, 'graf-scan'), exist_ok=True); os.makedirs(os.path.join(col, 'graf-src'), exist_ok=True)
    with open(full, 'rb') as f, gzip.GzipFile(os.path.join(col, 'graf.json.gz'), 'wb', 9, mtime=0) as g:
        g.write(f.read())
    rdf = os.path.join(ROOT, 'tools', 'graf', 'rdf.py')
    subprocess.run([sys.executable, rdf, '--in', full, '--out', '/tmp/graf-full.ttl'], check=True)
    with open('/tmp/graf-full.ttl', 'rb') as f, gzip.GzipFile(os.path.join(col, 'graf.ttl.gz'), 'wb', 9, mtime=0) as g:
        g.write(f.read())
    subprocess.run([sys.executable, rdf, '--open', str(upto)], check=True)
    for d in [os.path.join(ROOT, 'data', 'graf-scan')] + ([a[a.index('--scans') + 1]] if '--scans' in a else []):
        for f in glob.glob(os.path.join(d, 'f*.webp')):
            if int(os.path.basename(f)[1:4]) > upto:
                shutil.copy(f, os.path.join(col, 'graf-scan', os.path.basename(f)))
                if d == os.path.join(ROOT, 'data', 'graf-scan'):
                    os.remove(f)
    if '--src' in a:
        for f in glob.glob(os.path.join(a[a.index('--src') + 1], 'p*.txt')):
            if int(os.path.basename(f)[1:4]) > upto:
                shutil.copy(f, os.path.join(col, 'graf-src', os.path.basename(f)))
    print(f'open: {len(O["entries"])} articles (pp. 1–{upto}); private: {len(D["entries"])} articles')


if __name__ == '__main__':
    main(sys.argv[1:])
