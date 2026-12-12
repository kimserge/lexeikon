/* ---------- создание проекта с фото ---------- */
async function createProject() {
  const name = $('#npName').value.trim();
  const files = $('#npPhotos').files;
  const m = $('#npMsg');
  if (!name || !files.length) {
    m.className = 'msg err';
    m.textContent = 'Укажи имя и фото';
    return;
  }
  m.className = 'msg';
  m.textContent = 'Загрузка…';
  const photos = [];
  for (const f of files) {
    const b64 = await new Promise(resolve => {
      const rd = new FileReader();
      rd.onload = () => resolve(rd.result.split(',')[1]);
      rd.readAsDataURL(f);
    });
    photos.push({ name: f.name, data: b64 });
  }
  try {
    const tok = ls.get('cl_sess');
    const r = await fetch('https://lexeikon-projects.revsergeykim.workers.dev/col/create', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ' + tok
      },
      body: JSON.stringify({ name, photos })
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) {
      m.className = 'msg err';
      m.textContent = j.error || ('Ошибка ' + r.status);
      return;
    }
    m.textContent = 'Проект создан: ' + (j.project || name);
    $('#npName').value = '';
    $('#npPhotos').value = '';
    setTimeout(() => location.reload(), 800);
  } catch (e) {
    m.className = 'msg err';
    m.textContent = e.message;
  }
}
document.addEventListener('click', e => {
  if (e.target && e.target.id === 'npCreate') createProject();
});
