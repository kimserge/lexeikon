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
  весь словарь: `python3 tools/graf/rdf.py --in full.json --out graf-full.ttl` → `collexeikon/lexeikon/graf.ttl.gz` (делает split.py).
- Модель (OntoLex-Lemon, как у Cheikho/Чубинова): статья слова — `ontolex:LexicalEntry` (`canonicalForm` с огласовками книги,
  `ontolex:sense …/s0` с `skos:definition @de`); статья корня — `lexicog:Entry` с `graf:root` и `lexicog:describes`;
  строки-термины статьи — `…/t{i}` (`LexicalEntry` или `MultiwordExpression`, «~» раскрыта, `graf:asPrinted`);
  формы (Pl., u.) — `ontolex:otherForm`; этимология «(< ܩܠܝܬܐ < κελλίον)» — lemonEty (вложенная цепочка),
  сиглы Ch. K. L. Ma. Me. N. S. m. (Vorwort, S. II) — `graf:usedBy`; сноски — `graf:note`; ссылки «siehe» — `rdfs:seeAlso`;
  фрагменты скана — `graf:scan <…/data/graf-scan/fNNN.webp#xywh=…>`.
- Без входа в аккаунт приложение показывает только pp. 1–3 (`GRAF_OPEN`, `grafGate()` в index.html).
- Полная версия лежит в закрытом репозитории kimserge/collexeikon, папка `lexeikon/`: `graf.json.gz` (весь словарь),
  `graf.ttl.gz` (полный RDF), `graf-scan/fNNN.webp` (сканы pp. 4–120), `graf-src/pNNN.txt` (исходники транскрипции pp. 4–120).
  Worker отдаёт их только вошедшему пользователю: `GET /priv/graf.json`, `/priv/graf.ttl`, `/priv/graf-scan/fNNN.webp`
  (как ՆԲՀԼ). Приложение: `grafLoad` (словарь), `grafImg` (сканы), ссылка «RDF» в списке словарей.
- Правка: распаковать `graf.json.gz` → изменить → `python3 tools/graf/split.py full.json /path/to/collexeikon [--src DIR]`
  → коммит в обоих репозиториях.

## Строки-термины (подстатьи)

Строки `> A | B` (в graf.json `\x04 \x06A\x07 B\x05`) — это не примеры употребления, а термины статьи:
у корневых статей (طرح → طَرَحَ المزمور, طَرْح) и у слов (قنديل → صلاة القنديل). Внутренний маркер оставлен прежним
(на нём держатся редактор и предложенные исправления), но для b-graf приложение показывает такую строку как подстатью
(арабский термин полужирным, значение обычным шрифтом) и ищет по её арабскому заголовку как по заглавному слову
(`grafTerms()` в index.html; «~» раскрывается предыдущим термином). В RDF — отдельные `ontolex:LexicalEntry` / `MultiwordExpression`.

## Исправления опечаток книги

В исходнике: `⟦исправлено⇐напечатано⟧` (p. 73: `⟦gelesenen⇐gelesesen⟧`). conv.py превращает это в
`исправлено corr. Lêнапечатано`: в приложении исправленный текст выделен цветом,
за ним «(corr. Lê)»; нажатие показывает рядом зачёркнутое чтение книги. В RDF — исправленное чтение.
