# lsd2dsl — распаковка словарей ABBYY Lingvo (.lsd → .dsl)

Старые словари Promemo и другие словари Lingvo лежат в скомпилированном виде (`.lsd`).
Чтобы подключить такой словарь к LexEikôn, его сначала надо распаковать в текстовый DSL.

Здесь лежит без изменений пакет `lingvoreader` (проект lsdreader, sv99, лицензия MIT —
см. `LICENSE-lsdreader.md`; основан на lsd2dsl, nongeneric). Поддерживает Lingvo 11, 12, X3, X5, X6.

    cd tools/lsd2dsl
    python3 -m lingvoreader.lsdreader -i путь/к/словарю.lsd -o папка_вывода

На выходе: `словарь.dsl` (UTF-16), `словарь.ann` (аннотация), значок `.bmp`.

Дальше DSL превращается в формат LexEikôn скриптом `tools/dsl/dsl2json.py`.
