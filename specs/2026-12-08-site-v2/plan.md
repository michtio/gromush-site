---
id: PLAN-2026-12-08-site-v2
prd: SPEC-2026-12-08-site-v2
status: in-progress            # draft | approved | in-progress | done
approved_by: Michael Thomas
approved_on: 2026-12-17
---

# Plan: GroMush site v2

Source documents: `prd.md` (draft), `catalogue.md`, `vragen-anthony.md`, Anthony's material in `_resources/2026-11-22-mails-anthony/`, and the v1 plan (`specs/2026-10-19-gromush-site/plan.md`). Its architecture decisions AD1 to AD20 all stay: Python stdlib generator, `src/data/*.json` as the single data source, `mailto:` forms, trailing-slash URLs, the image pipeline, and the QA tools in `tools/`.

## Order

Michael's rule (2026-12-08): **fixes and adjustments to what exists come first, additions and new features last.**

- **Phase 1, fixes and adjustments (S1 to S6):** changes to existing pages, components and forms. No new pages, no prices, nothing that depends on the catalogue.
- **Phase 2, additions (S7 to S17):** the catalogue, prices, tier and product pages, pre-order, partner plans, sales points and the new content pages.

Within each phase, slices that are not blocked by an open question go first. The **Blocked by** line names the question in `vragen-anthony.md` (A1 to A15) or in the PRD.

## Architecture decisions (new in v2)

- **AD21 Catalogue in `src/data/varieties.json`, extended, not a new file.** Each variety gets these fields:
  - `sales_name`, `common_name`, `latin`, `tier` (`classic`, `select` or `exclusive`)
  - `growing` (`binnen`, `buiten` or both), `price_kg_excl` (integer euro), `status` (`beschikbaar`, `beperkt` or `binnenkort`), optional `status_note` ("vanaf voorjaar 2027")
  - `season` (per growing method), `shelf_life`, `image`
  - `featured` (boolean, R24): one of the two varieties per tier on the homepage, Anthony's choice; the build fails when a tier has more than two

  `grown_by` is dropped: Anthony grows every variety himself (A13). `status`, `status_note`, `season` and `featured` are the only fields the R23 sheet may overwrite.

  The v1 fields (taste scores and the like) stay where they exist. The build derives the tier ranges (R7) and consumer prices (×1.06, Belgian VAT on fresh vegetables and mushrooms; the rate gets a source line in `site.json`). A template that types a price range by hand fails a lint rule. `future_species.json` folds into this file.

  As built (S7, S8, 17 Dec): `growing` is a list (`["binnen", "buiten"]`), `season` an object with `binnen` and/or `buiten`, `image` an `images.json` id; `former_slugs` lists v1 product slugs that 301 to the variety. The six v1 varieties keep their v1 fields with `in_range: true` for the blocks that still show the v1 range (homepage ring, Zwammen grid, nav, audience pages, recipes) until S10 and S11 move them to the catalogue. Product page copy lives in `src/data/copy/<slug>.json` (one file per variety, format in `copy/_schema.md`), imported from Anthony's docs by `tools/import_copy.py` and cleaned per R16 and R16b. VAT rate, tier, status and growing labels: `site.json` `catalogue`. The hand-typed range check is a build check over `src/templates` (AC5 asks for a build failure), not a lint rule over `docs/`, where derived ranges and typed ones cannot be told apart. `future_species.json` stays until S14 rewrites Buitenkweek, which still reads it.
- **AD22 Pre-order list in `localStorage` under one key (`gromush.preorder.v1`), JSON list of variety slugs.** `preorder.js` owns it. Product pages and Bestel read and write it, and nothing leaves the browser except through the `mailto:`. A `storage` event keeps two open tabs in sync. Without JS the toggle buttons are not rendered and the Bestel form is a plain checkbox list.
- **AD23 Rounds from a rule, not a list.** `site.json.order_rounds` holds the rhythm: two rounds a month (A2), for example `{"type": "semi_monthly", "close_days": [15, 30], "close_time": "23:59"}` (OQ18). A close day past the end of the month falls on its last day (February). No delivery date is computed: delivery follows the harvest. `preorder.js` computes the current close and delivery date in Europe/Brussels (`Intl.DateTimeFormat` with `timeZone`), so the countdown never needs a rebuild. The build also renders the next close date as text for no-JS.
- **AD24 Pen strike as SVG, not text-decoration.** Each list item gets an absolutely positioned inline SVG path: a slightly wavy hand line, `stroke-dasharray` drawn by CSS transition. An `IntersectionObserver` on each question's target section (threshold ~0.5 or the section filling most of the viewport, 1 s dwell) adds `is-struck` to that question; questions without a target fall back to observing the item itself. With `prefers-reduced-motion` and the `is-struck` class set, the transition is off. The stroke colour is ink at reduced opacity, checked against the paper background so text contrast stays AA (R17).
- **AD25 Redirects: real 301s, forward pages as fallback.** The v1 `forward.html` layout already exists. Moved URLs get a forward page (`meta refresh` 0 plus `rel=canonical` to the new URL plus a visible link) and leave the sitemap. Since the site runs on Cloudflare static assets at gromush.be (spec 2026-12-17-gromush-be), `host_rules()` in `src/gen/build.py` also writes every moved URL as a 301 into `docs/_redirects`: the `redirects.json` entries (301 plus forward page) and, from S8, the moved product URLs from `varieties.json` `former_slugs` (301 only, no forward page; decisions log 17 Dec).
- **AD26 Navigation with seven items.** `validate_nav` in `src/gen/build.py` raises its limit from 6 to 7 (R1). The header must still fit at 1024 px without wrapping. If it does not, the ProefBox CTA moves into the Bestel submenu at < 1200 px. That is decided in S3 with screenshots, not guessed here.

- **AD27 Status sheet synced at build time (R23).** Anthony owns a Google Sheet with one row per variety slug and columns `status`, `status_note`, `season_binnen`, `season_buiten`, `uitgelicht` (R24: `featured`, ja/nee), published as CSV. A scheduled GitHub Action (daily at 05:00 Europe/Brussels, plus `workflow_dispatch`) fetches the CSV with `curl`, runs `tools/sync_sheet.py` (stdlib, `-I`), which validates every row against `varieties.json` (known slugs only, every slug present, status in the R4 set) and writes only those fields. On any error it exits non-zero and nothing is committed. If the data changed, the Action rebuilds `docs/` and commits to `main` as a bot commit; Pages redeploys as now. No secret is needed for a published CSV. The sheet URL lives in `site.json`, not in the workflow.
- **AD28 ProefBox as a box choice, not a gram builder (R13).** `forms.json` describes the two boxes (`slug`, name, price excl. VAT, grams, number of varieties). The S6 gram logic in `forms.js` is replaced by "pick a box, then exactly N varieties from the orderable list". Prices come from `forms.json`, never typed in the template.

## Standard gate

As v1 ("Standard gate and per-page bar"), unchanged: build with both bases, unit tests, `lint_content.py`, `check_links.py`, `overflow.py`, `check.py` at 390 and 1440, `nojs.py`, `fullshot.py` at 32 px, and Lighthouse mobile ≥ 90 on all four categories for the pages a slice touches. `lint_rules.json` gains the R16 claim list and the R16b debris list in S1, so every later slice is checked against them.

---

## Phase 1: fixes and adjustments

### S1: Pen strike-through on the shopping list, and lint rules

- **Deliverable:** the "Wat chefs/… écht willen weten" checklist note (`.aud-problem-note` in `layouts/audience.html`, on the four `/voor-wie/<slug>/` pages; corrected 2026-12-08, the first draft wrongly named `paper_note`) strikes item by item in pen. The "Boodschappenlijstje" bullet lists on the tier and Zwammen pages reuse it when S10 and S11 build them. `lint_rules.json` gets the R16 and R16b patterns.
- **R ids:** R17, R16 (lint part), R16b (lint part)
- **Layers:** `layouts/audience.html`, `static/css/site.css`, new `static/js/strike.js`, `tools/lint_rules.json`, test in `src/gen/tests/test_template.py`
- **Blocked by:** nothing
- **Verification gate:** standard gate on the four `/voor-wie/<slug>/` pages.
  - `tools/check.py` with a new `tools/strike.js` probe:
    - motion allowed: after scrolling each item into view and waiting 1.2 s, `.is-struck` count equals the item count;
    - `prefers-reduced-motion: reduce`: all items struck on load and `transition-duration` computes to `0s`.
  - `tools/contrast.js` on a struck item reports AA.
  - `lint_content.py docs` 0 hits with the new rules.
- **Manual checks:** the line looks drawn by hand, not a CSS underline; VoiceOver reads the items normally (SVG `aria-hidden`).
- **Size:** S. **Builder:** Opus builder agent.

### S2: Audience photos on Voor wie and the homepage

- **Deliverable:** the four audience cards use Anthony's photo per audience, from the "voor wie" mail, through `images.json` and `tools/images.py`.
- **R ids:** R21
- **Layers:** `src/data/images.json`, `src/data/audiences.json`, `src/static/img/r/` (rendered)
- **Blocked by:** nothing (A12 only asks whether the duplicate mail hid something)
- **Verification gate:** standard gate on `/voor-wie/` and `/`. A new test in `test_build.py` asserts each audience's `image` id exists in `images.json` and is one of the four new ids. `tools/images.py` exits 0.
- **Size:** S. **Builder:** Opus builder agent.

### S3: Navigation, redirects and "In de keuken"

- **Deliverable (done 2026-12-08):** the seven-item navigation. The header CTA hides between 900 and 1279 px (it is always in the Bestel submenu); the hamburger breakpoint moves from 900 to 1024 px so 900–1023 never wraps to two rows.
- **Original deliverable:** the seven-item navigation. `/inspiratie/` moves to `/in-de-keuken/` (recipes intact) and `/inspiratie/` becomes a temporary forward page until S14 builds the hub. Ons verhaal pages move under Kwekerij and Leveringsregio under Verkooppunten, with forward pages from every old URL. Submenu items for pages that do not exist yet are left out until their slice lands.
- **R ids:** R1, R2, R3 (move only)
- **Layers:** `src/data/nav.json`, `src/gen/build.py` (`validate_nav`), `templates/pages/` folder moves, `forward_pages`, `seo.py` (sitemap)
- **Blocked by:** A4 (submenu content). The top level is settled.
- **Verification gate:** standard gate on every page. A test in `test_build.py` lists every v1 URL from the v1 `sitemap.xml` and asserts each is a v2 page or a forward page to one. `check_links.py` 0 broken. `grep -c '/inspiratie/' docs/sitemap.xml` prints 0. Header screenshots at 1024, 1280 and 1440 with no wrap (AD26).
- **Size:** M. **Builder:** Opus builder agent.

### S4: November copy on the audience pages

- **Deliverable:** Chefs, Grootkeukens, Speciaalzaken and Thuis & MushLove (which becomes the Community page) carry Anthony's new copy, edited for R16, R16b and R16c. Blocks with prices, seasonal offer cards, or links to Bestel, Maandelijks or Verkooppunten are left out and noted for S10 to S13.
- **R ids:** R22 (these pages), R16, R16b, R16c
- **Layers:** `templates/pages/voor-wie/*`, `src/data/audiences.json`, images via `images.json`
- **Blocked by:** A13 (which varieties are bought in) for any "lokaal gekweekt" line. Until A13 is answered, those lines are worded about GroMush as a business ("lokaal geleverd"), not per variety.
- **Verification gate:** standard gate on the four pages. `lint_content.py` 0 hits. An edit list `specs/2026-12-08-site-v2/edits-anthony.md` (Dutch, per page: original, new, reason) exists and is linked from `vragen-anthony.md`.
- **Size:** M. **Builder:** Opus builder agent.

### S5: November copy on Homepage, Zwammen and Buitenkweek (non-commercial blocks)

- **Deliverable:**
  - **Homepage:** blocks 3 ("Wist je dat", with a meat comparison that follows R16), 6, 7 (indoor and outdoor, with the four-step outdoor photo series) and 8.
  - **Zwammen:** the "ambachtelijk", "vers en lokaal", "koken" and "seizoen" blocks.
  - **Buitenkweek:** the new copy.
  - **Mycelium:** the homepage animation plays on load, not on scroll (R18, first part).

  Price, tier and carousel blocks wait for S10.
- **R ids:** R22 (these pages), R18 (mycelium on load), R16, R16b
- **Layers:** `templates/pages/index.html`, `zwammen.html`, `ons-verhaal/buitenkweek`, `static/js/home.js`, images
- **Blocked by:** A12 for Buitenkweek (PDF missing), so that page waits. A7 for anything that presents the forest or logs as existing.
- **Verification gate:** standard gate on `/`, `/zwammen/`, `/kwekerij/buitenkweek/`. `tools/scrollprobe.py` shows the mycelium fully drawn within 3 s of load with no scroll. Lighthouse LCP < 2.5 s on `/`. Edit list updated.
- **Size:** M. **Builder:** Opus builder agent.

### S6: Form adjustments (ProefBox builder, Adopteer, privacy)

- **Deliverable:**
  - **ProefBox:** becomes a builder of 100 g steps per variety from Anthony's list, max 500 g, with an inline error past the maximum.
  - **Adopteer:** shows the bucket price and discounts, and the log option only if A7 says logs exist.
  - **Privacy policy:** mentions the new form types.
- **R ids:** R13, R15, R20 (form part)
- **Layers:** `src/data/forms.json`, `partials/form.html`, `static/js/forms.js`, `templates/pages/proefbox.html`, `ons-verhaal/adopteer`, `privacy`, tests in `test_forms.py`
- **Blocked by:** A8 (ProefBox free or paid) for the copy, A7 for the log option. The builder logic is not blocked.
- **Verification gate:** standard gate on `/proefbox/`, `/kwekerij/adopteer/`, `/privacy/`. `tools/func.js` run:
  - five varieties at 100 g opens the mailto with all five lines;
  - a sixth 100 g is refused with the 500 g message (AC10);
  - no-JS submits the plain form.
  - AC11 asserted by a build test with `flags.json` `adopt_logs: false`.
- **Size:** M. **Builder:** Opus builder agent.

---

## Phase 2: additions and new features

### S7: Catalogue data and price rules

- **Deliverable:** `varieties.json` holds all 39 varieties per AD21, corrected (Latin names, duplicates, seasons) and with statuses from Anthony's badges. The build derives tier ranges and consumer prices. Lint fails on hand-typed ranges.
- **R ids:** R4 (data), R6, R7, R16a, R16c (data)
- **Layers:** `src/data/varieties.json`, `src/gen/build.py` (`validate`, new `price_helpers`), `tools/lint_rules.json`, `test_products.py`
- **Blocked by:** nothing. All answers are in (10 and 17 Dec).
- **Verification gate:** unit tests: range equals min and max per tier (AC5); consumer price equals excl × 1.06 rounded to cents; a `vanaf:` variety has no route (superseded by A11: a `binnenkort` variety has a page, no price and is not on offer; tested that way). The build fails on a variety missing a required field. Standard gate.
- **Size:** M. **Builder:** Opus builder agent.

### S8: Product template v2

- **Deliverable:** one product template from Anthony's 14-section structure (Select and Exclusive docs, 10 Dec), rendered for **every** variety. Orderable ones show price (incl. VAT), season, shelf life and a "Zet op mijn pre-order" toggle slot (wired in S9). `binnenkort` ones show the status label, no price, no toggle, and the R12a notify request. Every page gets the "niet rauw eten" note (R16d). The softened origin lines go back to "lokaal gekweekt" (R16c). v1 variety URLs that change get a 301 in `_redirects` (AD25, as built).
- **R ids:** R4, R6, R12a, R16, R16b, R16c, R16d, R2 (product URLs)
- **Layers:** `templates/products/zwam.html`, `product_pages`, images (one per sales name from the zips)
- **Blocked by:** S7.
- **Verification gate:** standard gate on four products (one orderable per tier with one, plus one `binnenkort` Exclusive). Tests for AC3 (binnenkort page: label, no price, no toggle, notify form) and AC19 (`niet rauw` on every product page and In de keuken). Lighthouse ≥ 90 on one product.
- **Size:** L, so split per tier if a session does not fit. **Builder:** Opus builder agent.

### S9: Bestel: pre-order list, form and countdown

- **Deliverable:**
  - **Bestel page:** the two channels (R9a), varieties grouped by tier, quantity, pick-up point, contact fields, mailto, copy per R12, a WhatsApp link and a Lekker van Hier link.
  - **Nav:** Bestel submenu becomes Pre-order, Horeca, ProefBox, Adopteer (R1). Adopteer moves from `/kwekerij/adopteer/` to `/bestel/adopteer/` with a forward page (R2).
  - **List:** `preorder.js` (AD22) with the product-page toggle, and a counter badge on the "Bestel" nav item.
  - **Countdown:** per AD23 on Bestel and in the "Hoe bestel je" block.
  - **Privacy:** the policy gets its `localStorage` line.
- **R ids:** R1 (Bestel submenu), R2 (Adopteer move), R9, R9a, R10, R11, R12, R20
- **Layers:** new `templates/pages/bestel.html`, `static/js/preorder.js`, `forms.json`, `site.json.order_rounds`, product template, tests
- **Blocked by:** S8.
- **Verification gate:** standard gate on `/bestel/`. A `tools/func_preorder.js` probe covers:
  - AC6: two varieties, quantity, pick-up point, then submit gives a mailto body with every field;
  - AC7: missing fields show errors and open no mail;
  - AC8: tick on Bestel, product toggle shows the state, clear empties both;
  - AC9: with the clock overridden to one minute before close, after 61 s the next round is shown;
  - AC18: both channels, the WhatsApp link and the Lekker van Hier link are present;
  - no-JS: close date as text.

  A unit test covers the round computation across a DST change (last Sunday of March and of October) and the February close.
- **As built (17 Dec):** the probe is `tools/func_preorder.py` (driver, one Chrome so localStorage carries across pages, plus a no-JS load) running the phases of `tools/func_preorder.js`; the unit tests are `src/gen/tests/test_preorder.py` (`build.next_closes`, the Python twin of the browser computation, which renders the no-JS text). Adopteer gets a forward page and a 301 in `_redirects` (AD25). Horeca is left out of the submenu until S12, and the vaste-afname link follows it (`has_page`, decisions log 17 Dec). The countdown is `partials/countdown.html`, reused by S10's "Hoe bestel je" block.
- **Size:** L. **Builder:** Opus builder agent.

### S10: Homepage and Zwammen commercial blocks

- **Deliverable:**
  - **Homepage:**
    - block 2: the six featured varieties, two per tier grouped Classic, Select, Exclusive (R24: `featured_for_home()` in `src/gen/build.py`, with the fallback to the next orderable variety of the tier), as flip cards (sales name, common and Latin name, price incl. VAT, shelf life, harvest season, "Zet op mijn pre-order"), plus a link to /zwammen/;
    - block 4 tier cards with derived ranges;
    - block 9 ProefBox builder embed (from S6).
  - **Zwammen:** tier overview and the "Hoe bestel je" block.
  - **Audience pages:** the price and offer blocks held back in S4.
  - **Map scatter animation** (R18 SHOULD), behind a flag. It is dropped if `/` misses its budget.
- **R ids:** R4, R5 (overview), R6, R7, R18 (map, SHOULD), R22 (rest of these pages), R24
- **Layers:** `pages/index.html`, `zwammen.html`, `partials/flip_card.html`, `static/js/cards.js`, `home.js`, `flags.json`
- **Blocked by:** S7, S9
- **Verification gate:** standard gate on `/`, `/zwammen/`, the four audience pages. A unit test for `featured_for_home()` covers AC21 to AC23 (in place since S7) and a build test asserts the homepage shows its six. Lighthouse mobile ≥ 90 and LCP < 2.5 s on `/` with the map flag on. If not met, the flag goes off and a decisions-log row records the dropped SHOULD. The carousel is keyboard operable and has no autoplay (WCAG 2.2.2).
- **As built (17 Dec):** block 9 stays the S17 price-less ProefBox teaser (the builder embed is superseded by S17: the ProefBox is horeca-only and its excl.-VAT prices stay off consumer pages). Block 2 is `partials/offer_card.html` from `featured_for_home()`; block 4, Zwammen's tier overview and the audience pages' seasonal offer use `partials/offer_tiers.html` and `offer_range()` (ranges over the orderable varieties; decisions log 17 Dec). The map scatter is `flags.map_scatter` (on). Tests: `src/gen/tests/test_home_offer.py`.
- **Size:** L. **Builder:** Opus builder agent.

### S11: Tier pages Classic, Select, Exclusive

- **Deliverable:** three pages from one template. Orderable varieties link to their product page; `vanaf:` varieties are non-clickable "vanaf <jaar>" cards with no price; each page has the tier intro and the shared blocks.
- **R ids:** R5, R4
- **Layers:** new tier template, routes, nav children under Zwammen
- **Blocked by:** S7, A11 (Exclusive now or later), A14 (Exclusive intro)
- **Verification gate:** standard gate on the three pages. AC3 asserted by test on the Exclusive page.
- **As built (17 Dec):** `pages/zwammen/{classic,select,exclusive}.html` extend `layouts/tier.html` (tier from the page path; copy in `site.json` `catalogue.tier_pages`), cards in `partials/tier_card.html`, styles in `css/reeks.css`. `vanaf:` cards are `binnenkort` cards (S7, A11). "Hoe bestel je" and seizoen are `partials/how_to_order.html` and `partials/season_note.html`, shared with Zwammen. Nav: Zwammen children are the tier pages. Tests: `src/gen/tests/test_tiers.py`.
- **Size:** M. **Builder:** Opus builder agent.

### S12: Horeca (vaste afname)

- **Deliverable:** `/bestel/horeca/` with the vaste-afname copy (A2), "voorwaarden op aanvraag, volumekorting mogelijk", ChefBox, BistroBox and ProBox with their audiences (OQ21), and one "Vraag je formule aan" form. No public terms.
- **R ids:** R8, R14, R6 (excl. label)
- **Blocked by:** nothing.
- **Verification gate:** standard gate on `/bestel/horeca/`. A func probe checks the form mailto has formula, business, rhythm, volume and contact. AC17 as a lint rule over the whole build (no "% korting", "winkelmarge", "vanaf 20 kg").
- **As built (17 Dec):** `pages/bestel/horeca.html` with `css/horeca.css`, form `forms.json` "horeca", probe `tools/func_horeca.js` (run on `/bestel/horeca/?formule=BistroBox`), lint rule `R8-terms` in `tools/lint_rules.json`, tests `src/gen/tests/test_horeca.py`. The S9 vaste-afname links and the S10 homepage link switched by themselves (`has_page`); Chefs block 4 links here.
- **Size:** M. **Builder:** Opus builder agent.

### S13: Verkooppunten

- **Deliverable:** a sales and pick-up point list from a new `src/data/points.json` (Polderveld as shop, Lekker van Hier as pick-up points linked to its platform), the existing town pages under "Regio's", the R1 Verkooppunten submenu, and the "Word verkooppunt of afhaalpunt" form. The Bestel pick-up select reads the same file.
- **R ids:** R15a, R9 (pick-up list source)
- **Blocked by:** point details (PRD content dependencies). A2 is answered.
- **Verification gate:** standard gate on `/verkooppunten/`. A test asserts the Bestel select options equal `points.json`. `check_links.py` allowlist gains the partners' domains only if they are linked.
- **As built (17 Dec):** `src/data/points.json` (validated by `validate_points` in `src/gen/build.py`), `pages/verkooppunten/index.html` rewritten around it (the v1 map is the "Regio's" block, `#regios`), nav `{"from": "points"}` (anchors `/verkooppunten/#<slug>`), forms.json "verkooppunt" and the preorder pick-up select `options_from: points`. Tests: `src/gen/tests/test_points.py`. Lekker van Hier was already linked (S9), so `check_links.py` needed no change.
- **Amended (17 Dec, Anthony's answers):** the Bestel field is "levering" (Afhalen of levering): the points.json pick-up labels (Polderveld only) plus "Persoonlijke levering (zelfstandigen en zaken)"; Lekker van Hier has no pick-up label (delivery partner, own pick-up points). Quantities start at 500 g. `site.json` `lekker_van_hier.url` is the GroMush filter of their webshop. Delivery copy in `partials/countdown.html`, `partials/how_to_order.html`, Bestel and Verkooppunten: when the harvest is ready, with a notification.
- **Size:** M. **Builder:** Opus builder agent.

### S14: New content pages and the Inspiratie hub

- **Deliverable:** Lekker gezond, De paddenstoel and Voedselbos (with the roots animation, R18), and the Inspiratie hub linking In de keuken, Lekker gezond, Onze soorten, De paddenstoel, Voedselbos and Community. The temporary forward on `/inspiratie/` from S3 is removed.
- **R ids:** R3, R16, R18 (roots), R22
- **Blocked by:** nothing; A7 says Voedselbos is a page about today. Binnenkweek and Buitenkweek (his 10 Dec Buitenkweek doc: block 1 photo "Hangende boomstammen met oesterzwammen", block 4 copy, "Soorten voor later", "Hou me op de hoogte") join this slice.
- **Verification gate:** standard gate on the four pages. A nutrition table test: units consistent and a source line present (R16). Reduced motion: roots fully drawn, no animation.
- **Size:** L, so split Voedselbos off if needed. **Builder:** Opus builder agent.
- **As built (18 Dec):** pages `pages/inspiratie/index.html`, `pages/inspiratie/lekker-gezond.html`, `pages/inspiratie/de-paddenstoel.html` and `pages/kwekerij/voedselbos.html` on `layouts/process.html`, styles `css/natuur.css`; Buitenkweek rewritten per his 10 Dec doc. Nutrition tables: `src/data/nutrition.json` (validated by `validate_nutrition`), `partials/nutrition_table.html`, template global `nutrition()`; the homepage uses it too. Roots: `partials/roots.html` (generated SVG), `js/roots.js`. Outdoor varieties for later: `partials/later_species.html` (replaces `future_species.json`, removed). Redirect `/inspiratie/` removed from `redirects.json`. Gate: `src/gen/tests/test_content_s14.py` (nutrition table test over the whole build, hub, nav, A7, roots markup and reduced-motion CSS) and the browser probe `tools/roots.js` (via `tools/check.py`, with and without `REDUCED_MOTION=1`). Lint: R23-timing and R23-offer retired, R23-ours narrowed, A7-outdoor-now added (decisions log 18 Dec). Voedselbos was not split off.

### S16: Status sheet sync (R23)

- **Deliverable:** AD27: `tools/sync_sheet.py`, `.github/workflows/sync-sheet.yml`, the sheet URL in `site.json`, and a one-page Dutch how-to for Anthony (which columns he may change, allowed values, that changes show the next morning or after "Run workflow"). Michael creates the sheet from `varieties.json` and shares it with Anthony.
- **R ids:** R23
- **Layers:** new tool and tests in `tools/tests/test_sync_sheet.py`, workflow file, `site.json`
- **Blocked by:** S7 (the fields it writes).
- **Verification gate:** unit tests for AC20 against fixture CSVs: valid change writes only the allowed fields; unknown status, unknown slug and missing slug each exit non-zero with `varieties.json` unchanged. One manual `workflow_dispatch` run against a test copy of the sheet produces a bot commit only when data changed.
- **Size:** S. **Builder:** Sonnet builder agent.

### S17: ProefBox as paid discovery boxes (R13)

- **Deliverable:** AD28: the ProefBox page and form rebuilt for horeca around Mini Discovery and Chef Discovery, with his settlement rule, the first-order offer text, the homepage block 9 embed and every "gratis ProefBox" string (nav, CTA, site.json, copy) replaced. The S6 gram builder and its tests are removed.
- **R ids:** R13, R6 (labels)
- **Blocked by:** nothing.
- **Verification gate:** `tools/func_proefbox.js` rewritten for AC10. `grep -ri gratis docs/` returns nothing about the ProefBox. Standard gate on `/proefbox/` and `/`.
- **Size:** M. **Builder:** Opus builder agent.

### S15: Site-wide pass

- **Deliverable:** every page on the standard gate. The sitemap lists only v2 URLs. Every v1 URL resolves. The edit list is complete for Anthony. No newsletter (P5).
- **R ids:** R2, R19, R20
- **Verification gate:** `tools/qa.sh` over every page in `docs/sitemap.xml`, all green; AC2 test; AC14 (axe 0 serious or critical, Lighthouse budgets).
- **Size:** M. **Builder:** Opus builder agent, then `craft-code-reviewer`-style review by a Sonnet reviewer per R id.

## Coverage

| R | Slices |
|---|---|
| R1 | S3, S9, S13 |
| R2 | S3, S8, S9, S15 |
| R3 | S3, S14 |
| R4 | S7, S8, S10, S11 |
| R5 | S10, S11 |
| R6 | S7, S8, S10, S12 |
| R7 | S7, S10 |
| R8 | S12 |
| R9, R9a | S9, S13 |
| R10, R11, R12 | S9 |
| R12a | S8 |
| R13 | S6 (superseded), S17 |
| R14 | S12 |
| R15 | S6 |
| R15a | S13 |
| R16 | S1, S4, S5, S8, S14 |
| R16a | S7 |
| R16b | S1, S4, S5, S8 |
| R16c | S4, S7, S8 |
| R16d | S8 |
| R17 | S1 |
| R18 | S5, S10, S14 |
| R19 | every slice, S15 |
| R20 | S6, S9, S15 |
| R21 | S2 |
| R22 | S4, S5, S10, S14 |
| R23 | S16 |
| R24 | S7 (data, selection function), S10 (homepage block), S16 (sheet column) |

## Can start once approved, without Anthony's answers

Phase 1 (S1 to S6) is built and live (PR #3). All of Anthony's answers are in (10 and 17 Dec), so every Phase 2 slice can start once the PRD and plan are approved: S7 first (the catalogue), then S8 to S14, S16 and S17, then S15.

## Risks

- **Mailto length:** a full pre-order body with many varieties can exceed the ~1,800-character mailto limit (v1 AD7). The body lists slugs and quantities compactly, and the free-text message is truncated first.
- **Seven nav items at 1024 px:** AD26 has a fallback.
- **Image weight:** Anthony's PNGs run up to 15 MB each. Everything goes through `tools/images.py`, and only the images a page uses are rendered.
- **Anthony's answers may change Phase 2 shape** (above all A2: if orders run through Lekker van Hier, S9 shrinks to a link). PRD first, then this plan.
