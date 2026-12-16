# Hübschmann (b-hub): правила оформления карточек

Источник: H. Hübschmann, *Armenische Grammatik. I. Theil: Armenische Etymologie*, Leipzig 1897
(общественное достояние). Скан: archive.org `ArmenischeGrammatik`, страница книги = страница PDF − 24.
OCR LexEikôn: Tesseract (`hye+deu+grc+lat+syr`, для сирийского раздела ещё `heb`: сирийские формы
напечатаны еврейским квадратным письмом).

## Сборка
    python3 tools/hub/parse.py tools/hub/src/ocr tools/hub/src/entries.json
    python3 tools/hub/syrmatch.py tools/hub/src/entries.json data/brk.json tools/hub/src/syr.json
    python3 tools/hub/build.py        # data/hub.json, data/hub-struct.json
    python3 tools/hub/rdf.py          # data/lod/hub.ttl

- Заголовок: армянское слово из OCR, сверенное со словниками армянских словарей LexEikôn
  (`src/armlex.json`) и с транслитерацией Хюбшмана (`hwfix.py`). Статус в `hub-struct.json`:
  `lex` найдено в словнике, `fixed` исправлено, `ocr` не проверено, `translit` армянское не
  распознано и заголовок — транслитерация.
- Сирийские источники связаны с Брокельманом (`syrmatch.py`) по согласному остову еврейской формы,
  по транслитерации и по общей латинской глоссе; в карточку и RDF идут только `high` и `medium`.

## Порядок внутри карточки (`card.py`)
Порядок книги сохраняется: OCR слишком шумный, чтобы отрывать глоссы от слов.
1. Шапка: заголовок. Транслитерацию Хюбшмана не повторяем, её показывает приложение.
2. Основа в «кружке»: `(i-St.)`, `(i-a St., gen. tig)` → `\x02i-a St., gen. tig\x03`.
3. Армянская часть: значения в ‘…’ (кавычки OCR приводятся к ‘ ’), греческие соответствия.
   Источники (локусы) не стоят внутри перевода: каждая группа источников — отдельной серой строкой
   под текстом, к которому относится (`‘Meile’` / `Mt. 5, 41, MGg. 603, 15, Erznk. Mt., Leb. d. Väter`).
   Группа начинается с сокращения с точкой (Mt. MGg. Erznk. FB.) и продолжается по номерам, мелким
   сокращениям (p. d. u. s. w.) и словам того же названия (Leb. d. Väter). Языковые и грамматические
   сокращения (Lat. Np. Lw. arab. gen. St. …, список `NOSRC`) группу не начинают.
4. Происхождение: каждое уравнение `= syr. …`, `= np. …`, `gr. …` — своей строкой, язык в «кружке»;
   его источники тоже отдельной серой строкой.
   Для сирийского, найденного у Брокельмана, мусор OCR еврейской формы заменяется заголовком
   Брокельмана, в конце серым `Brockelmann p. N`.
5. Рассуждение книги (`Vgl. …`, `Das Wort fehlt …`, `— …`) — серым (`\x0e…\x0f`).
6. Раздел и номер книги серым: `Syrische Wörter 34`.
7. Последняя строка: страница с фрагментом скана (`\x0bp. 304\x0c\x12h0330:…\x13`), перед ней пустая.

## RDF
OntoLex-Lemon + lemonEty: `ontolex:LexicalEntry` (`xcl`), `hub:transliteration`, значение
`skos:definition` @de, `hub:section`, `hub:number`, `hub:scan`; `ety:Etymology` с `rdfs:comment`
(уравнение книги), `hub:sourceLanguage`, для сирийского `ety:etySource` → статья `brk`.
