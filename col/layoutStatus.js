/* ---------- статус разметки строк ----------
   Разметка (autolayout.json / layout.json) готовится заранее и грузится вместе с проектом;
   в браузере ничего не «выполняется». Показываем коротко, есть ли она у проекта. */
function checkLayoutStatus(){
  const box=document.getElementById('layoutStatus');if(!box)return;
  const ui=(document.documentElement.lang||'ru').slice(0,2);
  const n=Object.keys((typeof AUTO==='object'&&AUTO)||{}).length+Object.keys((typeof LAY==='object'&&LAY)||{}).length;
  const T={ru:['Разметка строк готова','Разметки строк у проекта нет'],fr:['Réglure prête','Pas de réglure pour ce projet'],en:['Line layout ready','No line layout for this project']}[ui]||['Разметка строк готова','Разметки строк у проекта нет'];
  box.style.color=n?'green':'#b86e00';box.textContent=n?T[0]:T[1];
  setTimeout(()=>{box.textContent=''},n?2500:5000);
}
