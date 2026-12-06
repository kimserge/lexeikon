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
- Language: Jastrow's «ch.» (Chaldaic) = Aramaic → `tg:'arc'`; «h. a. ch.», «ch. = h.» → `tg:'mix'`;
  otherwise (Mishnaic) Hebrew. The Heb./Aram. sub-filter of the app uses it.
- Card: head line = other headwords, grammar labels (\x02m.\x03, \x02ch.\x03 …), root √, etymology;
  senses `1)`, `2)` and verbal stems (\x02Pi.\x03, \x02Ithpa.\x03 …) on their own lines;
  passages cited \x0b…\x0c (their Sefaria refs → `jas:attestation`); cross-references `X ↗`
  (homograph number as superscript: `אָב² ↗`).
- Homographs numbered in the order of the book: `1.אַבָּא`, `2.אַבָּא`.
- Search: an Aramaic word typed in Syriac script also finds Jastrow (ܐܒܐ → אבא, final letters restored).
- Loaded lazily with the Hebrew/Aramaic group (`LAZY.jas='he'`).
