# Jastrow (b-jas)

Marcus Jastrow, *A Dictionary of the Targumim, the Talmud Babli and Yerushalmi, and the Midrashic Literature*,
London: Luzac / New York: Putnam 1903. Public domain. Text: Sefaria digitization
("London, Luzac, 1903", `digitizedBySefaria`, license "Public Domain"; Sefaria: no use restrictions).

- Fetch: every entry via `https://www.sefaria.org/api/v3/texts/Jastrow, <hw>`, walking `next` from each letter
  (`Jastrow, א` … `Jastrow, שׁ`, `Jastrow, ת`); raw JSONL `{ref, text, next}` is kept outside the repo.
  32 512 entries (2026-12-06).
- `python3 tools/jas/build.py RAW_DIR` → `data/jas.json` (cards) + `data/jas-struct.json` (structure);
  `python3 tools/jas/rdf.py` → `data/lod/jas-1.ttl` (lexicon, א–ל) + `data/lod/jas-2.ttl` (מ–ת), OntoLex-Lemon
  as for Tchoubinof / Künzle / Gismondi.
- Language: the dictionary is treated as Aramaic throughout — every entry `tg:'arc'` (tag «арам.», shown under the
  Aramaic sub-filter of «Heb/Aram»), RDF `@arc` / `lime:language "arc"`. Jastrow's own «ch.» / «h. a. ch.» is kept in
  the structure (`jastrowLang`) and in RDF (`jas:jastrowLanguageLabel`).
- Card (tools/jas/parse.py → `jasCard()` in index.html): glosses first, the rest folded.
  Sefaria markup: `<i>` = translation, `<span dir=rtl>` = quotation, `<a data-ref=…>` = passage, `<b>1)</b>` = sense,
  `<br/><strong>Ithpa.</strong>` / `<i>—Pi.</i>` = stem, `[…]` = editorial note.
  Lines: head (other headwords, labels, √, etymology); `\uE0C3` stem + form; `\uE0C0` sense / `\uE0C1` further gloss
  (number ‖ form ‖ gloss ‖ note); `\uE0C2` example (quotation ‖ translation ‖ place ‖ Sefaria ref) and `\uE0C4` places
  → folded «примеры N · места M»; `\uE0C5` see also; `\uE0C6` textual notes (brackets, parentheses with ed., Ar., Ms.,
  Var., read …) → folded «критика текста N». «Ib.» is resolved to the real place.
  A block = one gloss (or form / phrase) with its examples; a '—' in Jastrow's text starts a new block.
- Struct (`data/jas-struct.json`): entry → sections (stem, form) → senses (n, blocks, tc) → blocks (prefix, gloss, note,
  ex[q, tr, place, ref], places, see, xrefs).
- RDF: a block = `ontolex:LexicalSense` (skos:definition = translation only); examples `lexicog:usageExample`
  (rdf:value @arc/@he, jas:translation @en, jas:place, dct:source Sefaria); `jas:attestation`; `jas:textualNote`.
- Known limits: the end of an example's English rendering is not marked (≈7 % still hold an unlinked place);
  ≈10 % of examples have no translation in the book.
- Homographs numbered in the order of the book: `1.אַבָּא`, `2.אַבָּא`.
- Search: an Aramaic word typed in Syriac script also finds Jastrow (ܐܒܐ → אבא, final letters restored).
- Loaded lazily with the Hebrew/Aramaic group (`LAZY.jas='he'`).
