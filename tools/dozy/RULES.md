# Dozy, Supplément aux dictionnaires arabes (1881) — b-dozy

Источник: R. Dozy, *Supplément aux dictionnaires arabes*, 2 vol., Leyde: Brill 1881 (скан archive.org b3136178x_0001/0002).
Лексикон: т. I, с. 1 = PDF с. 43 (`OFF[1]=42` в build.py).

- `tools/dozy/src/pNNNN.txt` — транскрипция печатной страницы (т. I):
  - `@L3 HW<TAB>текст` — статья, начинающаяся на строке 3 левой колонки (`R` — правая); по этим меткам
  - `@L16^ HW` — то же, но фрагмент скана начинается на строку выше (заголовок корня не попал в полосы)
    `build.py` режет фрагменты скана (`\x12d1NNNN:x0,y0,x1,y1\x13`, тысячные ширины страницы);
  - `> форма | текст` — слово корня (подстатья, в приложении — красным с новой строки; ищется как заглавное);
  - `{Bait. I, 16 a}` — ссылка на источник с цифрами (серым техническим шрифтом, на месте, `\x0b…\x0c`);
    `{(berb.)}` — помета языка (`\x02…\x03`); `{V}` — порода глагола (значок, как у Шейхо);
  - `_…_` — курсив книги; в LexEikôn толкования прямым шрифтом.
- Значения, разделённые в книге «—», — каждое с новой строки, без нумерации.
- Заглавные слова — с огласовкой **только как в печати** (по скану 600 dpi: `heads.py` делает лист начал строк);
  ключ поиска — без огласовки. «أَا» печати → «آ».
- Сверка заглавных слов — с арабским переводом (Takmilat al-maʿājim, пер. al-Nuʿaymī) только для внутренней проверки:
  он не публикуется и не цитируется (в нём есть ошибки: آثوا вместо آتوا печати).
- `python3 tools/dozy/heads.py T1 <pdfpage> L|R` → `bands/…json` + лист `/tmp/h_…png`;
  `python3 tools/dozy/build.py --scans T1.pdf` → `data/dozy.json`, `data/dozy-scan/d1NNNN.webp`.
- RDF: `python3 tools/dozy/rdf.py` → `data/lod/dozy.ttl` (OntoLex-Lemon как у Шейхо и Графа): статья слова —
  `ontolex:LexicalEntry`, статья корня — `lexicog:Entry` с `dozy:root` и `lexicog:describes` слов корня; значения
  (по «—») — `ontolex:LexicalSense` со `skos:definition`@fr, породы — `dozy:stem`; ссылки — `dozy:source`
  (`dozy:siglum src:…` + `dozy:locus`), сиглы — `dozy:Source` (потом связать со «Liste des auteurs cités»);
  пометы (berb.), (esp.) … — lemonEty `borrowing`; `dozy:scan` — фрагменты скана. Ссылки на RDF в интерфейсе нет.
- Ditto: тире вместо ابو в списке ابو … раскрыто («ابو بريص»), чтобы форма искалась.

- «X ou Y», «X et Y» сразу после заглавного слова или слова корня: Y — второй вариант написания; build.py выделяет его как форму (красным), rdf.py пишет ontolex:otherForm с dozy:variantSpelling.
