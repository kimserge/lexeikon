# Durand – Cheikho 1897 (b-che): структура и RDF

Источник: A. Durand, L. Cheikho, *Elementa grammaticae Arabicae cum chrestomathia, lexico variisque notis*,
Beryti 1897, Lexicon pp. 419–485 (+ Omissa p. 485, Typographica menda p. 486). Карточки — `data/che.json`
(латинский текст книги и английский перевод LexEikôn), сканы — `data/che-scan/cNNN.webp` (1200 px).

- `python3 tools/che/build.py` → `data/che-struct.json` (структурная модель карточек)
- `python3 tools/che/rdf.py` → `data/lod/che.ttl` (OntoLex-Lemon, как у Künzle, Чубинова и Payne Smith)

## Модель
- Заглавное слово LexEikôn — корень без огласовки (`che:header`); каноническая форма — первое огласованное
  слово карточки (`قَتَلَ`, `هَيْكَل`); у глагола — `lexinfo:partOfSpeech verb` и гласный имперфекта `(o)`.
- Значения: `s0` — основная порода (или само имя); породы II–X — отдельные значения `s-II` … `s-X`
  (`che:stem`, `che:stemForm` — форма породы, если напечатана: `VIII اِتَّحَدَ`).
- Формы (`ontolex:otherForm`): все арабские слова карточки, кроме словосочетаний, — масдары и imp. глагола,
  производные слова корня (`تَوْحِيد`, `وَاحِد`, `وَحْدَة` …) с их переводом (`che:gloss` @la/@en), их pl., f.,
  comp., n. unit. (`che:label` и `lexinfo:number/gender/degree`, `che:formOf`); `et` после формы с меткой —
  вариант (`وَاحِد f. وَاحِدَة et أَحَد` → `che:variantOf`); слово внутри строки породы связано с ней
  (`che:inSense`: `VI … مُتَعَالٍ supremus`).
- Словосочетания (`هِمَّة عَلْيَاء`) и примеры книги (`\x04…\x05`) — `ontolex:MultiwordExpression` с собственным
  значением и `lexicog:usageExample` значения (или `che:usageExample` формы).
- `Ch. 220, 3` / `Gr. 157, 8°` → `che:reference`; `v. وحد` → `rdfs:seeAlso`; фрагменты скана → `che:scan`
  (`…/data/che-scan/c457.webp#xywh=…`).

## Отображение в приложении
`cheForms()` в index.html: арабские слова в начале каждого отрезка карточки (между «; ») — формы корня
(красный полужирный, `b.fm`): глагол, масдары, imp., производные слова, их pl./f./comp.; слово внутри
толкования, не управляемое меткой (`dixit: تَوْحِيد`, `quare? …`), тоже начинает новую форму; словосочетание
с переводом (`قَامَ فِي النَّاس orationi publicæ præfuit`) — пример (серым). Слово или сочетание с отсылкой к месту Хрестоматии (`جَهْدَهُمْ, Ch. 246, 14`) — тоже пример (в RDF —
MultiwordExpression/LexicalEntry с `che:exampleOfTheBook` и `che:reference`); исключение — заглавное слово
карточки (`دَيْدَن, Ch. 213, 10`). Отсылка к Грамматике (`حَبَّذَا, Gr. 67, 1°`) остаётся при форме.

Вёрстка (v5.140): каждая форма и каждый пример — с новой строки; породы II–X — значками, как номера значений
у Künzle; строки, отделённые от строки породы (`III … / جِهَاد expeditio sacra`), — с отступом под ней.

## Этимологии (v5.142)
Как у Чубинова: в `che.json` этимология — серый курсив `\x0e…\x0f`, этимон — `\x10…\x11`
(`جَهَنَّم Gehenna, ⟨ex heb. ⁅גי בני הנם⁆ vallis filiorum Hinnom …⟩`). Их 10: آمِين, تِنِّين, جَهَنَّم, دِرْهَم, زُنَّار,
سِلِّيح, عَنْز, قِسِّيس, قِنْدِيل, مَار. В RDF — lemonEty: `ety:etymology` → `ety:EtyLink` (`etyLinkType`
borrowing для ex / vox / v. syr., cognate для cfr.) → `ety:Etymon` с меткой @he/@syc/@grc/@la; корень
(`a rad. ܬܢܢ fumavit`) — `che:isRoot`. Этимология относится к слову, за которым стоит (лемма или форма).
