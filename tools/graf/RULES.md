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
  весь словарь: `python3 tools/graf/rdf.py --out graf-full.ttl` (вне репозитория) → шифруется в `data/graf-x/graf-full.ttl.bin`.
- Модель (OntoLex-Lemon, как у Cheikho/Чубинова): статья слова — `ontolex:LexicalEntry` (`canonicalForm` с огласовками книги,
  `ontolex:sense …/s0` с `skos:definition @de`); статья корня — `lexicog:Entry` с `graf:root` и `lexicog:describes`;
  строки-термины статьи — `…/t{i}` (`LexicalEntry` или `MultiwordExpression`, «~» раскрыта, `graf:asPrinted`);
  формы (Pl., u.) — `ontolex:otherForm`; этимология «(< ܩܠܝܬܐ < κελλίον)» — lemonEty (вложенная цепочка),
  сиглы Ch. K. L. Ma. Me. N. S. m. (Vorwort, S. II) — `graf:usedBy`; сноски — `graf:note`; ссылки «siehe» — `rdfs:seeAlso`;
  фрагменты скана — `graf:scan <…/data/graf-scan/fNNN.webp#xywh=…>`.
- Без входа в аккаунт приложение показывает только pp. 1–3 (`GRAF_OPEN`, `grafGate()` в index.html).
- Полная версия зашифрована (AES-256-GCM, `tools/graf/protect.py`): `data/graf-x/graf.bin` (весь graf.json),
  `data/graf-x/fNNN.bin` (сканы pp. 4–120), `data/graf-x/graf-full.ttl.bin` (полный RDF), `tools/graf/src-x.bin`
  (исходники транскрипции pp. 4–120). В открытом виде в репозитории только pp. 1–3.
  Ключ — секрет `GRAF_KEY` Worker'а (Cloudflare); `GET /bkey/graf` отдаёт его только вошедшему пользователю.
  Приложение (`grafLoad`, `grafImg`) расшифровывает словарь и сканы в браузере; в списке словарей ссылка «RDF» скачивает полный RDF.
- Правка: `GRAF_KEY=… python3 tools/graf/protect.py --decrypt data/graf-x/graf.bin full.json` → изменить →
  `python3 tools/graf/rdf.py` (полный и `--open 3`) → `GRAF_KEY=… python3 tools/graf/protect.py full.json --open 3 --ttl graf-full.ttl [--src DIR]`.
  Сканы pp. > 3 нужно перед этим вернуть в data/graf-scan (расшифровать fNNN.bin) или не трогать: protect.py шифрует только найденные webp.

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
