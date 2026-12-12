// Вставить в server/projects-worker.js
// сразу после строки:
//   if (request.method === 'GET' && P[1] === 'me') return reply({ nick: user.nick, admin, status: 'approved' });
// и перед строкой:
//   const cpath = String(url.searchParams.get('path') || '').replace(/^\/+/, '');

        // create new project with photos
        if (request.method === 'POST' && P[1] === 'create') {
          const b = await body();
          const name = clean(b.name, 80);
          if (!name || !/^[\w\s.-]{1,80}$/.test(name)) return reply({ error: 'name' }, 400);
          const photos = Array.isArray(b.photos) ? b.photos : [];
          if (!photos.length) return reply({ error: 'photos' }, 400);
          const slug = name.replace(/[^a-zA-Z0-9._-]+/g, '_').slice(0, 60) || 'proj';
          const base = 'projects/' + slug + '/';
          let txt = '@title ' + name + '\n@lang gez\n';
          const ghCol = (p, opt = {}) => fetch('https://api.github.com/repos/' + COLREPO + '/contents/' + p.split('/').map(encodeURIComponent).join('/'), {
            ...opt, headers: { Authorization: 'Bearer ' + (env.COL_GITHUB_TOKEN || env.GITHUB_TOKEN), 'User-Agent': 'collexeikon', 'X-GitHub-Api-Version': '2022-11-28', Accept: 'application/vnd.github+json', ...(opt.headers || {}) }
          });
          for (let i = 0; i < photos.length; i++) {
            const ph = photos[i];
            const fname = (ph.name || ('page' + (i + 1) + '.jpg')).replace(/[^a-zA-Z0-9._-]/g, '_');
            const b64 = String(ph.data || '').replace(/\s/g, '');
            if (!b64) continue;
            const path = base + 'photos/' + fname;
            let r = await ghCol(path, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: 'photo ' + fname + ' [' + user.nick + ']', content: b64 }) });
            if (!r.ok) return reply({ error: 'upload', detail: fname }, 502);
            txt += '@page photos/' + fname + '\n(строка 1)\n(строка 2)\n\n';
          }
          const bytes = new TextEncoder().encode(txt);
          let bin = '';
          for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
          const r2 = await ghCol(base + 'text.txt', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: 'create project ' + name + ' [' + user.nick + ']', content: btoa(bin) }) });
          if (!r2.ok) return reply({ error: 'text.txt' }, 502);
          return reply({ ok: true, project: slug, pages: photos.length });
        }
