/* ---------- создание проекта с фото и языком ---------- */
const LANGS = [
  ['syr', 'сирийский'],
  ['gez', 'геэз'],
  ['ka', 'грузинский'],
  ['grc', 'древнегреческий'],
  ['hy', 'армянский'],
  ['cop', 'коптский'],
  ['ar', 'арабский'],
  ['he', 'иврит'],
  ['la', 'латинский'],
  ['cu', 'церковнославянский'],
  ['en', 'английский (словарь)'],
  ['fr', 'французский (словарь)'],
  ['de', 'немецкий (словарь)'],
  ['it', 'итальянский (словарь)'],
  ['ru', 'русский (словарь)']
];

function initLangSelect() {
  const sel = document.getElementById('npLang');
  if (!sel || sel.options.length) return;
  LANGS.forEach(([code, name]) => {
    const o = document.createElement('option');
    o.value = code;
    o.textContent = name;
    sel.appendChild(o);
  });
}

async function createProject() {
  const name = $('#npName').value.trim();
  const lang = $('#npLang') ? $('#npLang').value : 'gez';
  const files = $('#npPhotos').files;
  const m = $('#npMsg');
  if (!name || !files.length) {
    m.className = 'msg err';
    m.textContent = 'Укажи имя и фото';
    return;
  }
  m.className = 'msg';
  m.textContent = 'Загрузка фото…';
  const photos = [];
  for (let i = 0; i < files.length; i++) {
    const f = files[i];
    m.textContent = `Загрузка ${i + 1} / ${files.length}…`;
    const b64 = await new Promise(resolve => {
      const rd = new FileReader();
      rd.onload = () => resolve(rd.result.split(',')[1]);
      rd.readAsDataURL(f);
    });
    photos.push({ name: f.name, data: b64 });
  }
  m.textContent = 'Создание проекта…';
  try {
    const tok = ls.get('cl_sess');
    const r = await fetch('https://lexeikon-projects.revsergeykim.workers.dev/col/create', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + tok
      },
      body: JSON.stringify({ name, lang, photos })
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) {
      m.className = 'msg err';
      m.textContent = j.error || ('Ошибка ' + r.status);
      return;
    }
    m.textContent = 'Проект создан. Разбивка на строки запущена на GitHub…';
    $('#npName').value = '';
    $('#npPhotos').value = '';
    setTimeout(() => location.reload(), 1500);
  } catch (e) {
    m.className = 'msg err';
    m.textContent = e.message;
  }
}

document.addEventListener('DOMContentLoaded', initLangSelect);
document.addEventListener('click', e => {
  if (e.target && e.target.id === 'npCreate') createProject();
});
