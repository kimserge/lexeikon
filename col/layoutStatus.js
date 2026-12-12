/* ---------- статус разбивки на строки ---------- */
async function checkLayoutStatus(projectName) {
  const box = document.getElementById('layoutStatus');
  if (!box) return;
  box.textContent = 'Проверка разбивки…';
  try {
    const tok = ls.get('cl_sess');
    const r = await fetch('https://lexeikon-projects.revsergeykim.workers.dev/col/raw?path=projects/' + encodeURIComponent(projectName) + '/autolayout.json', {
      headers: { Authorization: 'Bearer ' + tok }
    });
    if (r.ok) {
      box.textContent = 'Разбивка на строки готова';
      box.style.color = 'green';
    } else {
      box.textContent = 'Разбивка на строки выполняется…';
      box.style.color = '#b86e00';
      setTimeout(() => checkLayoutStatus(projectName), 15000);
    }
  } catch (e) {
    box.textContent = 'Не удалось проверить статус';
  }
}
