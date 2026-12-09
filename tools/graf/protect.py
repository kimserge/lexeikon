#!/usr/bin/env python3
"""Graf (© CSCO): split the dictionary into an open part and an encrypted full part.

usage: GRAF_KEY=<base64 key> python3 tools/graf/protect.py FULL.json [--open 3] [--src DIR] [--ttl FULL.ttl]
       GRAF_KEY=… python3 tools/graf/protect.py --decrypt data/graf-x/graf.bin OUT   (get the full files back)

The key is the Cloudflare secret GRAF_KEY of the projects Worker (server/projects-worker.js, GET /bkey/graf gives it to
signed-in users only); it is never stored in the repository.

Writes
  data/graf.json                  the open part: articles of pp. 1–OPEN (shown without signing in)
  data/graf-x/graf.bin            the whole dictionary (graf.json), AES-256-GCM: 12-byte IV + ciphertext with tag
  data/graf-x/fNNN.bin            the page images of pp. > OPEN (webp), same encryption; data/graf-scan/ keeps pp. 1–OPEN
  data/graf-x/graf-full.ttl.bin   the RDF of the whole dictionary (tools/graf/rdf.py --out …)
  tools/graf/src-x.bin            tar.gz of the transcription sources pNNN.txt of pp. > OPEN (tools/graf/src keeps pp. 1–OPEN)
"""
import base64, io, json, os, re, sys, tarfile, glob
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def key():
    k = os.environ.get('GRAF_KEY') or open(os.path.expanduser('~/.graf_key')).read()
    return base64.b64decode(k.strip())


def enc(data):
    iv = os.urandom(12)
    return iv + AESGCM(key()).encrypt(iv, data, None)


def dec(blob):
    return AESGCM(key()).decrypt(blob[:12], blob[12:], None)


def page(e):
    return int(re.search(r'\x0bp\. (\d+)', e[1]).group(1))


def main(a):
    if a[0] == '--decrypt':
        open(a[2], 'wb').write(dec(open(a[1], 'rb').read()))
        return
    full = a[0]
    upto = int(a[a.index('--open') + 1]) if '--open' in a else 3
    X = os.path.join(ROOT, 'data', 'graf-x')
    os.makedirs(X, exist_ok=True)
    raw = open(full, 'rb').read()
    D = json.loads(raw)
    open(os.path.join(X, 'graf.bin'), 'wb').write(enc(raw))
    O = dict(D)
    O['entries'] = [e for e in D['entries'] if page(e) <= upto]
    open(os.path.join(ROOT, 'data', 'graf.json'), 'w', encoding='utf-8').write(
        json.dumps(O, ensure_ascii=False, separators=(',', ':')))
    n = 0
    for f in sorted(glob.glob(os.path.join(ROOT, 'data', 'graf-scan', 'f*.webp'))):
        p = int(os.path.basename(f)[1:4])
        if p > upto:
            open(os.path.join(X, f'f{p:03d}.bin'), 'wb').write(enc(open(f, 'rb').read()))
            os.remove(f); n += 1
    if '--ttl' in a:
        t = a[a.index('--ttl') + 1]
        open(os.path.join(X, 'graf-full.ttl.bin'), 'wb').write(enc(open(t, 'rb').read()))
    if '--src' in a:
        src = a[a.index('--src') + 1]
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w:gz') as tz:
            for f in sorted(glob.glob(os.path.join(src, 'p*.txt'))):
                tz.add(f, arcname=os.path.basename(f))
        open(os.path.join(ROOT, 'tools', 'graf', 'src-x.bin'), 'wb').write(enc(buf.getvalue()))
        for f in glob.glob(os.path.join(ROOT, 'tools', 'graf', 'src', 'p*.txt')):
            if int(os.path.basename(f)[1:4]) > upto:
                os.remove(f)
    print(f'open: {len(O["entries"])} articles (pp. 1–{upto}); encrypted: {len(D["entries"])} articles, {n} page images')


if __name__ == '__main__':
    main(sys.argv[1:])
