# Graf, Verzeichnis arabischer kirchlicher Termini (b-graf)

Источник: G. Graf, *Verzeichnis arabischer kirchlicher Termini*, CSCO 147, Subsidia 8, Louvain 1954
(djvu в Dropbox `IRSB/LexEikôn/arabe/graf`; стр. книги P = стр. djvu P+7). Словарь — с. 1–120.

- `src/pNNN.txt` — транскрипция страницы: `заглавное<TAB>текст`; `> арабское | перевод` — пример (строка с «—»
  в книге или сочетание с ~); `+ …` — продолжение статьи с предыдущей страницы; `{Pl.}` — помета;
  `[[…]]` — сноска книги на месте знака сноски.
- Арабское пишется как напечатано (огласовки — только видимые); заглавное слово без огласовок, огласованная форма
  книги — в начале карточки (как у Cheikho). Коптский — заглавными уникодными буквами (ⲀⲠⲀ), греческий с ударениями.
- Тильда (~ = заглавное слово): в примерах (RTL) — в логическом порядке (`خروج ~` = خروج ابيطافيوس),
  внутри немецкого текста — в зрительном порядке печати.
- `integrate.py N` собирает `data/graf.json` (с. 1–3 предыдущей сессии + src) и сканы `data/graf-scan/fNNN.webp`;
  фрагменты скана (`\x12fNNN:x0,y0,x1,y1\x13`, тысячные ширины) — по строкам статей (`seg.py`).

## RDF и доступ (9.12.2026)

- `python3 tools/graf/rdf.py --open 3` → `data/lod/graf.ttl` (открытая часть, pp. 1–3);
  `python3 tools/graf/rdf.py --out data/lod/graf-full.ttl` → весь словарь (pp. 1–120).
- Модель (OntoLex-Lemon, как у Cheikho/Чубинова): статья слова — `ontolex:LexicalEntry` (`canonicalForm` с огласовками книги,
  `ontolex:sense …/s0` с `skos:definition @de`); статья корня — `lexicog:Entry` с `graf:root` и `lexicog:describes`;
  строки-термины статьи — `…/t{i}` (`LexicalEntry` или `MultiwordExpression`, «~» раскрыта, `graf:asPrinted`);
  формы (Pl., u.) — `ontolex:otherForm`; этимология «(< ܩܠܝܬܐ < κελλίον)» — lemonEty (вложенная цепочка),
  сиглы Ch. K. L. Ma. Me. N. S. m. (Vorwort, S. II) — `graf:usedBy`; сноски — `graf:note`; ссылки «siehe» — `rdfs:seeAlso`;
  фрагменты скана — `graf:scan <…/data/graf-scan/fNNN.webp#xywh=…>`.
- Без входа в аккаунт приложение показывает только pp. 1–3 (`GRAF_OPEN` и `grafGate()` в index.html);
  это скрытие в интерфейсе, а не защита данных: `data/graf.json` и сканы остаются в публичном репозитории.
