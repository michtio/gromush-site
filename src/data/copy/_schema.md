# Product copy schema (GroMush v2, plan S8, AD21)

Written by `tools/import_copy.py` (Select, Exclusive) and by hand from the Classic PDF; read by `src/gen/build.py` (`load_copy`, checked in `validate_varieties`) and rendered by `templates/products/zwam.html`.

One JSON file per variety: `src/data/copy/<slug>.json`. It holds ONLY the text that is published on the product
page, already cleaned. The product page header (sales name, common name, Latin, status, price, seasons, image)
comes from `src/data/varieties.json`, not from this file.

```json
{
  "_source": "productpagina-classic.pdf (22 Nov 2026), blocks 1-14; edits: see specs/2026-12-08-site-v2/edits-anthony.md",
  "tagline": "Puur van kleur. Veelzijdig van smaak.",
  "labels": ["Binnenkweek", "Buitenkweek"],
  "intro": ["paragraph", "paragraph"],
  "sections": [
    {"role": "about", "title": "Alles over Blanco Mush", "lead": "optional one-line subtitle", "blocks": [ ... ]}
  ]
}
```

- `tagline` (optional): the one-line hook under the name.
- `labels` (optional): his caps chips ("BINNENKWEEK · BUITENKWEEK · WINTERVARIËTEIT"), each in sentence case
  ("Wintervariëteit"). Never "Medical mushroom". Season strings do not go here.
- `intro`: the intro before the first numbered section: paragraph strings or blocks (below).
- `sections`: in Anthony's order. `title` is his heading WITHOUT the number ("Alles over Blanco Mush", not
  "01 · Alles over ..."); the page numbers them itself. `lead` (optional) is a one-line subheading right under the
  title ("Versheid begint bij bewaren.").

Roles (pick the closest; `other` if none fits):
`about` (Alles over X, the four info blocks), `availability` (Beschikbaarheid / Wanneer is X beschikbaar),
`appearance` (Uiterlijk / Uiterlijk in detail), `taste` (Hoe smaakt hij / Smaakprofiel), `kitchen` (Gebruik in de
keuken / In de keuken / X in de keuken / Van keuken tot bord / Smaak en verwerking), `process` (Van kwekerij tot
keuken / Van kweker tot keuken), `audiences` (Voor wie / Interessant voor verschillende keukens), `order`
(Beschikbaar bij GroMush / Beschikbaarheid en bestelling / Bestellen), `storage` (Bewaren), `cleaning`
(Schoonmaken / Reinigen), `tip` (Tip van GroMush), `growing` (Binnen- en buitenkweek / Buiten teelt), `others`
(Andere variëteiten / Ontdek onze andere oesterzwammen: only its lead line is used, the page lists the tier), `vision` (Waar GroMush voor staat / De GroMush-visie),
`other`.

Blocks (each an object with exactly one key):
- `{"p": "text"}` paragraph
- `{"h": "text"}` small subheading inside a section
- `{"ul": ["item", ...]}` bullet list; `{"ol": ["item", ...]}` numbered steps
- `{"facts": [["Label", "text"], ...]}` label/value pairs (the four "Alles over" blocks Uiterlijk / Teelt & seizoen /
  Smaak & textuur / Teeltkarakter; the audience blocks Chefs / Grootkeukens / Speciaalzaken / MushLove community;
  "01 — Groeien" style steps as ["Groeien", "text"])
- `{"table": [["Kenmerk", "Beschrijving"], ["Vorm", "Schelpvormig"], ...]}` first row is the header row
- `{"big": "JAARROND"}` a display label (his big season words), sentence case allowed
- `{"tip": "text"}` a "GroMush-tip" / "Tip:" line, without the "GroMush-tip:" prefix
- `{"note": "text"}` small print (his italic disclaimers, "Culinaire indicatie, geen wetenschap.")
- `{"warning": "text"}` his safety "Belangrijk" boxes, kept word for word

Inline markup inside any string: `**bold**` and `*italic*` only (Latin names in *italic*). Nothing else, no HTML.

## Cleaning rules (R16, R16b, R16c of specs/2026-12-08-site-v2/prd.md)

Leave out entirely, and list each omission (variety, block, original text, reason) in your report:
- CTA labels ("CTA - PRE-ORDER", "CTA: PRE-ORDER DEZE ZWAM", "CTA - IN DE KEUKEN →", "RESERVEER", "HOU ME OP DE HOOGTE"),
  wireframe labels ("Blok 1", "1. Introductieblok", "De vier informatieblokken", "Voor FLORIDA Mush behouden we...").
- The shared strip "Zo bak je paddenstoelen op hun best / Ontdek onze favoriete bakstijlen / ✓ ..." (the page renders
  it once from a partial). Note per variety whether it was present (`"bakstijlen": true` at top level).
- The status badge, season header lines and the Latin/common-name header: those live in varieties.json.
- Nutrition: every "Voeding(swaarde)" section and table, and a "Voeding" item inside "Alles over"; also any
  "bron van ...", "vetarm", "caloriearm", "boordevol goede eigenschappen", "Gezondheid eerst", antioxidants,
  bioactive substances. Reason: R16 (no nutrition claim without a sourced table; S14 does nutrition).
- Notes to the web designer or to Anthony (e.g. "Kleine opmerking voor je website...", "moet nog bij La Mycosphère
  worden bevestigd", disambiguation notes such as "De King Pearl die hier beschreven wordt, is een variëteit binnen
  Pleurotus ostreatus" when written as a note), citation debris ("USU+1", "Kew+1", "...+1"), to-dos.
- "Leverancier: La Mycosphère" rows. "Herkomst" rows become "Lokaal gekweekt door GroMush" (R16c: he grows every
  variety himself; "in Knokke-Heist" only for indoor growing).
- Cross-link lists that name other varieties ("Grijze oesterzwam — Hartig · umami · stevig", "Pink Mush"): keep only
  the section title and its one-line lead; the page generates the links.
Fix obvious typos (AUGST -> augustus, "Beschikbaarhei d" -> Beschikbaarheid, broken words from PDF line wraps,
hyphenation) and rebuild tables whose cells pdftotext split over lines. Keep everything else word for word: do not
invent, summarise or add facts. Dutch stays Dutch.
