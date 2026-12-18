---
id: SPEC-2026-12-08-site-v2
title: GroMush site v2 (Anthony's November 2026 feedback round)
status: in-progress            # draft | approved | in-progress | done | superseded
owner: Michael Thomas (Bleu Chaud)
approved_by: Michael Thomas
approved_on: 2026-12-17
linear:
supersedes: SPEC-2026-10-19-gromush-site (in part; see "Reversals")
---

# GroMush site v2

Source material: Anthony Watteeuw's feedback mail "Feedback - GroMush : website" (22 Nov 2026) and 21 follow-up mails (22 to 24 Nov 2026), one per page, with 20 Google Drive PDFs and zips. Everything is saved in `_resources/2026-11-22-mails-anthony/` (`mail/` per mail, `drive/` the Drive files, `text/` the `pdftotext` output). The variety catalogue extracted from his product PDFs is `catalogue.md` next to this PRD. The v1 spec (`specs/2026-10-19-gromush-site/`) stays the record of the launch build; this PRD changes only what is listed here.

Anthony's answers to `vragen-anthony.md` came as four shared Google Docs (10 and 11 Dec 2026): "Vragen+antwoord - website GroMush", "Productpagina Select soorten" (12 varieties), "Productpagina Exclusive soorten" (18 varieties) and "Buitenkweek pagina". Their text is saved in `_resources/2026-12-10-docs-anthony/` (git-ignored). The docs' image placeholders are not used. Where an answer changed a requirement, the requirement text below says so with "(A<n>, 10 Dec)".

## Problem and outcome

The v1 site (in `docs/`, on GitHub Pages) sells six oyster mushrooms through requests: a free ProefBox, a contact form and a few audience intake forms, with no prices. In November Anthony sent a new direction:

1. He now sells (or will sell) about 40 varieties, each with a GroMush "Mush" sales name (Blanco Mush, Solar Mush, Royal Mush...), grouped in three price tiers: **Classic, Select, Exclusive**, and split into indoor and outdoor growing.
2. He wants **prices and availability visible**, because their absence holds back purchases ("De kans op onmiddellijke aankoop wordt geremd doordat prijs en beschikbaarheid ontbreken").
3. He wants a **pre-order rhythm with a countdown**, so orders tell him what to grow for the next harvest.
4. New navigation: **Zwammen · Voor wie · Inspiratie · Bestel · Kwekerij · Verkooppunten · Contact**, about 10 new pages and rewritten copy on about 10 existing ones.
5. Seven forms: Pre-order, Abonnement, Adopteer, Verkooppunt, Nieuwsbrief, Proefbox, Contact.
6. A "pen strike-through" animation on the shopping-list component, on more pages.

Once v2 ships, a visitor sees which varieties GroMush grows, at what price per kilo and in which harvest round, picks varieties across pages, and sends a pre-order to Anthony before the round's countdown ends. Professionals find the partner plans (ChefBox, BistroBox, ProBox), and anyone can find a pick-up point. **All of it stays a static front end**: no CMS, no server, no paid service. Anthony's constraint is cost; it was also the v1 decision (Q13, Q14).

## Reversals of v1 decisions (Anthony's call; accepted 2026-12-08)

It is his site, and these reverse v1 decisions he made or we made for him. Each needs a yes from Michael (for Anthony) before the PRD is approved. Listed so nobody reverts them back by reading the v1 PRD.

| v1 decision | v2 brief says | Proposed |
|---|---|---|
| Q4: no prices, tiers, discounts, formulas or adoption prices anywhere | Prices per kilo per variety, tier price ranges, adoption €79 / €89 with 10% / 20% volume discount, partner plans with "tot 15% korting" and "winkelmarge van 30%" | Follow the brief, with the price-law rules in R6 to R8. See OQ1 and OQ5. |
| "Extra species sold later, not on the launch site" and "no product pages for species not sold" | Full range of about 40 varieties on tier pages and the homepage carousel | Follow the brief, but only what is **orderable now** is orderable; the rest is shown as "vanaf 2027" (R4). |
| Q16/Q17: outdoor growing is a plan, no forest, no log adoption, no forest imagery | Voedselbos page about a real Polderveld partnership; log adoption €89 "goed voor 2 à 3 jaar oogst"; Exclusive species "beschikbaar vanaf 2027" | Follow the brief: A7 (10 Dec) confirms the Polderveld partnership and inoculated logs exist now, log adoption is for sale, Voedselbos is a page about today and the forest photos may be shown as GroMush's. |
| Q8: home cooks pick up at Anthony's home address, not on the site | Pick-up at Polderveld and at Lekker van Hier points; Verkooppunten page | Follow the brief. |
| Non-goal: no newsletter (not in v1 at all) | Nieuwsbrief form | Stays out (P5): Michael, 17 Dec. |
| Nav and URLs (Zwammen, Voor wie, Ons verhaal, Leveringsregio, Inspiratie, Contact) | Zwammen, Voor wie, Inspiratie, Bestel, Kwekerij, Verkooppunten, Contact; Inspiratie becomes "In de keuken" | Follow the brief, with redirects (R2). |

## Where we push back

These are the parts of the brief that need a CMS, a server, a paid service or ongoing work from someone, or that will not work as written. In each case there is a front-end-only alternative. They are listed openly so Anthony can choose: it stays his site.

**P1. "Pre-order system" as an order system.** The brief and the mockup promise that an order "wordt geregistreerd", that the customer gets "een bevestiging per e-mail" and that orders "worden verzameld" when the countdown stops. A static site can do none of that. It cannot store an order, total the orders of a round, check stock, or send an automatic confirmation.
*Alternative (proposed):* the pre-order page is a form that builds a pre-filled email to info@gromush.be, the same `mailto:` way as every v1 form. The countdown runs in the browser from the round dates (R11). Anthony confirms each order personally, as he does now, and totals them himself. The copy says "Anthony bevestigt je bestelling persoonlijk", not "je ontvangt een bevestiging". If he later wants automatic order collection, the cheapest real step is a free form service that writes to a Google Sheet he owns. That is a third-party processor (GDPR, a DPA, the privacy policy) and outside this PRD.

**P2. Live availability, volumes and "het aanbod van de maand".** The flip-card backs want "volumes", "beschikbaarheid" and a monthly offer. Anything that changes per round needs someone to update it. Without a CMS, that is a change to the repo and a rebuild, each round, and Anthony cannot do it himself.
*Alternative (proposed):* the site shows what changes slowly: tier, price, indoor or outdoor, harvest season, shelf life, and a per-variety status of `beschikbaar`, `beperkt` or `vanaf 2027`. These live in the one data file the build already reads. Anthony mails changes and Michael rebuilds: a five-minute change, not per round. No live stock counts or kilos left. If he insists on updating it himself, the option is a Google Sheet that a scheduled GitHub Action reads at build time. That costs nothing and makes no visitor-side request to Google, but it is a new moving part.
*Outcome (A3, 10 Dec):* the status per variety plus season is enough, and he wants to change it per season himself in a Google Sheet. That is the Sheet option above, now R23.

**P3. Subscriptions and partner plans with monthly commitments.** ChefBox, BistroBox and ProBox carry a "maandelijks afname-engagement". The site cannot run a subscription: no billing, no recurring orders, no account.
*Alternative (proposed):* each plan has a "Vraag je partnerformule aan" request form (R14). The commitment, rhythm and prices are agreed by mail or phone, outside the site.

**P4. Adoption with "regelmatige foto's & video's".** This is fine as a promise, as long as the updates go by mail or WhatsApp. A "volg de groei online" page per adopter would need accounts and uploads, which is the v1 non-goal "no live tracker", and it stays out.

**P5. Newsletter.** A real newsletter needs a mailing tool with double opt-in, unsubscribe links and a consent record (GDPR). The free tiers (Brevo, MailerLite) are third-party processors, against the v1 "no third-party service" rule, and someone has to write the newsletters.
*Options:* (a) drop the form until Anthony actually plans to send one (recommended); or (b) a `mailto:` "zet me op de lijst" request with explicit consent text, a manual list in Anthony's mailbox and manual unsubscribe. That is legal but clumsy, and it breaks down past a few dozen people.
*Outcome:* Anthony answered (A6) that he wants two newsletters, one for GroMush business customers and one for MushLove. He has no newsletter or mailing tool today, so Michael ruled (17 Dec) that it stays out of v2: option (a). It comes back as its own spec once he has a tool and a first issue to send.

**P6. Selection that persists across pages.** The pre-order brief wants the chosen varieties to stay ticked when the visitor goes to a product page and comes back. That is fine in the front end: `localStorage` in the visitor's own browser, nothing sent anywhere. It is strictly necessary for a service the visitor asked for, so no consent banner (ePrivacy art. 5(3) exemption). It is noted here because it adds the site's first stored state, and the privacy policy gets one line about it (R20).

**P7. The "pen strike-through when read" animation.** The site cannot know what someone has read, only what has scrolled into view. The proposal is to strike each item when it has been fully in view for about a second, in order, once per page load. With reduced motion the strike lines are drawn at once with no animation. Fine, cheap, and built first because it does not depend on anything else (R17).

**P8. Animations elsewhere.** The brief asks for three more: mycelium spreading on page load on the homepage ("géén scroll animatie"), mushrooms scattering out of the route map while scrolling, and roots growing towards each other on Voedselbos. All are front end and all are possible, but each costs performance budget and build time. Proposed: mycelium on load (reuse the v1 hero generator) and the Voedselbos roots as a one-time in-view SVG draw, both MUST. The map scatter is a SHOULD that is dropped first if the homepage misses its performance budget (R18).

**P9. Range claims that are not true yet.** About half the catalogue is outdoor growing "beschikbaar vanaf 2027", and the whole Exclusive tier is outdoor. Exclusive would then be a page of nothing orderable at prices up to €75/kg. The brief's homepage says "Alle beschikbare (seizoens) paddenstoelen", which the site may not claim for varieties that do not exist yet (v1 honesty rule, and consumer law on misleading offers). Proposed: R4 below.
*Outcome (A11, 10 Dec):* every Exclusive variety may go online now, marked "binnenkort", and he wrote a full product page for each. So unavailable varieties get a product page too, clearly marked and without an order option (R4).

**P10. Health and nutrition copy.** Lekker gezond and Inspiratie say paddenstoelen contain "antioxidanten en bioactieve stoffen" and compare nutrition with meat. Reishi, Lingzhi and Turkey Tail (Trametes) are known as functional or medicinal mushrooms, and the copy leans that way ("fascinerende functionele paddenstoelen"). Under EU Regulation 1924/2006 only authorised claims are allowed, even on consumer pages: this is the v1 R2a rule. The nutrition tables also contradict each other (catalogue.md, contradictions). Proposed: R16. Separately, whether Reishi, Lingzhi and Trametes may be sold as fresh food in Belgium at all is a question for the FAVV (food safety agency) or Anthony's own advisor, not for the website (OQ9).
*Outcome (A9, 10 Dec):* Anthony confirms they are allowed. His new Select and Exclusive copy already avoids health claims and says so ("GroMush doet daarom geen medische of therapeutische claims"). R16 still applies to every line.

## Users and context

Unchanged from v1 (chefs, large kitchens, speciality shops, home cooks and the MushLove community, search visitors, Anthony), plus:

- **Pick-up and sales-point partners.** Shops, farm shops and local businesses that might stock GroMush or act as a pick-up point. They come through Verkooppunten.
- **Lekker van Hier customers.** Lekker van Hier is a local distribution platform with its own monthly order round and pick-up points. It handles its own orders and deliveries; the site links to it (A2).

## Scope

- New navigation and URL structure, with redirects from v1 URLs.
- A variety catalogue of about 40 varieties in the build's data source. Each variety has a sales name, a common name, a Latin name, a tier, indoor or outdoor growing, a price per kilo, a status, a season and a shelf life. Classic, Select and Exclusive tier pages are generated from it.
- Product pages per variety from one template, for every variety: orderable ones with price and pre-order, the others marked "binnenkort" with a notify request (R4).
- Updated copy on Homepage, Zwammen, Voor wie (new photos per audience), Chefs, Grootkeukens, Speciaalzaken, Community (Thuis & MushLove), Buitenkweek, and Inspiratie, which becomes "In de keuken".
- New pages: Bestel (pre-order), Horeca (partner arrangements, was "Maandelijks"), Adopteer (moves under Bestel), Verkooppunten with Polderveld and Lekker van Hier, Lekker gezond, De paddenstoel, Binnenkweek, Voedselbos, Classic, Select, Exclusive.
- Forms, all `mailto:` like v1: Pre-order, Horeca-aanvraag, Adopteer, Verkooppunt or afhaalpunt, ProefBox (two paid discovery boxes), Laat me weten (unavailable varieties), Contact. No newsletter (P5).
- A pre-order countdown computed in the browser from a round rule in the data file: two rounds a month.
- Variety status and season maintained by Anthony in a Google Sheet, pulled in at build time (R23).
- Animations: pen strike-through on shopping lists, mycelium on load (homepage), Voedselbos roots, map scatter (SHOULD).

## Non-goals

- No CMS, database, server-side code, accounts, cart with checkout, or online payment. Unchanged from v1.
- No automatic order registration, order totals or confirmation emails (P1).
- No live stock or volume counters (P2).
- No subscription billing or recurring orders (P3).
- No per-adopter growth tracker pages (P4).
- No newsletter, signup form or mailing tool (P5; Michael, 17 Dec).
- No analytics, tracking or social embeds. Unchanged.
- No order options or prices for varieties that are not orderable now (R4).
- No public partner terms, discounts or margins for horeca or shops (A5).
- No French or English. No move to gromush.be in this spec: the domain goes through Anthony's Cloudflare account and gets its own short spec (base path `/` instead of `/gromush-site/`, DNS, HTTPS).

## Requirements

### Structure and navigation

- **R1** The main navigation MUST be (the v1 build check of at most six items is raised to seven): Zwammen · Voor wie · Inspiratie · Bestel · Kwekerij · Verkooppunten · Contact. Submenus per A4 (10 Dec): **Kwekerij** De kweker, Binnenkweek, Buitenkweek, Voedselbos; **Bestel** Pre-order, Horeca, ProefBox, Adopteer; **Verkooppunten** Polderveld (winkel), Lekker van Hier (afhaalpunten), Regio's (the v1 town pages). Adopteer moves from Kwekerij to Bestel, and its Phase 1 URL redirects (R2). A submenu item for a page that does not exist yet is left out until its slice ships. (MUST)
- **R2** Every v1 URL that moves MUST redirect to its v2 page (meta refresh plus canonical, since GitHub Pages has no server redirects), and the sitemap MUST list only v2 URLs. (MUST)
- **R3** The current Inspiratie page MUST become "In de keuken" with its recipes intact. "Inspiratie" becomes a hub page with Anthony's new copy: Lekker gezond, In de keuken, Onze soorten, Het verborgen leven, Voedselbos, Community. (MUST)

### Range, tiers and prices

- **R4** Each variety MUST carry a status: `beschikbaar`, `beperkt` or `binnenkort` (optionally with a start season, for example "vanaf voorjaar 2027"). This follows Anthony's BESCHIKBAAR / NIET BESCHIKBAAR badges in his product docs. Every variety gets a product page (A11, A14). Only `beschikbaar` and `beperkt` varieties show a price, can be picked in the pre-order and appear in the homepage carousel. A `binnenkort` variety's page and tier card show the status label, no price and no pre-order toggle, and carry the R12a notify request instead. (MUST)
- **R5** Each tier page (Classic, Select, Exclusive) MUST list its varieties from the data file, with Anthony's tier copy and the shared "Hoe bestel je" and seizoen blocks. (MUST)
- **R6** Anthony's prices are per kilo excl. VAT (A1: Classic €21–25, Select €25–29, Exclusive €29–75). Every price shown MUST be per kilo, and on pages aimed at consumers it MUST include VAT. Belgian law (WER Book VI) requires the total price for consumers. Prices "excl. btw" may appear only on pages that address professionals only (Chefs, Grootkeukens, Speciaalzaken, Horeca, ProefBox: horeca only per OQ20), labelled "excl. btw". Pages read by both show both, consumer price first. (MUST)
- **R7** Tier price ranges MUST be derived from the variety prices in the data file, never typed in separately, so they cannot contradict each other again (catalogue.md, contradictions). (MUST)
- **R24** The homepage MUST show two featured varieties per tier (Classic, Select, Exclusive), six in total, plus a link to /zwammen/. Anthony chooses the featured varieties (`featured: true` in varieties.json, later an "uitgelicht" column in his Google Sheet, R23). When a featured variety is `binnenkort`, the build MUST show the next orderable variety of the same tier in its place, so the homepage never shows a variety that cannot be ordered. If a tier has fewer than two orderable varieties, it shows what it has. (MUST; Michael, 17 Dec)
- **R8** Horeca and shop terms MUST NOT be published (A5): no discount percentages, volume tiers or margins. The Horeca page says that terms are on request and that volume discounts are possible. (MUST)

### Ordering

- **R9** The Bestel page MUST let a visitor pick varieties grouped by tier. Each variety links to its product page. For each round the visitor gives an approximate total quantity (minimum 500 g: 500 g, 1 kg or a larger quantity; Anthony, 17 Dec), how they receive the order (private customers pick up at Polderveld, the pick-up point of the Verkooppunten list; businesses get personal delivery; Anthony, 17 Dec), name, email, optional phone and an optional message. On submit their mail app opens a pre-filled mail to info@gromush.be. The page also offers the other channels Anthony takes pre-orders on (A2): a WhatsApp link (`site.json.whatsapp`) and a link to GroMush's products on the Lekker van Hier webshop (`site.json.lekker_van_hier`), a delivery partner with its own pick-up points that handles orders on its platform. (MUST)
- **R9a** The Bestel page MUST explain the two channels in Anthony's words (A2): **pre-order** every 15 days for occasional restaurants, home cooks and new customers, delivered by harvest; and **vaste afname** for horeca partners with agreed volumes and delivery moments, which links to Horeca. (MUST)
- **R10** The variety selection MUST persist in the visitor's browser (`localStorage`) across pages and visits until they send or clear it. Every product page MUST have a "Zet op mijn pre-order" toggle that shows the current state. (MUST)
- **R11** The Bestel page and the "Hoe bestel je" block MUST show a countdown to the close of the current round, computed in the browser from the round rule in the data file: rounds close on the 15th and the 30th of each month (OQ18, 17 Dec; in February, on the last day). The page shows the close date, not a computed delivery date: delivery follows the available harvest (A2); when the harvest is ready the customer gets a notification (Anthony, 17 Dec), and no copy ties delivery to the round close. After a round closes, the countdown MUST roll over to the next round without a rebuild. Without JavaScript it shows the next close date as text. (MUST)
- **R12** Order copy MUST NOT promise automatic confirmation or registration. It MUST say that Anthony confirms personally, how payment works (bank transfer or cash, as in v1), that the minimum order is 500 gram, and that delivery follows the harvest with a notification (Anthony, 17 Dec). (MUST)

### Other conversion

- **R12a** Product pages for unavailable varieties replace Anthony's "BRENG ME OP DE HOOGTE" and "RESERVEER" buttons with a `mailto:` "Laat me weten wanneer ze er zijn" request, like the v1 Buitenkweek interest form: no stored list. (MUST)
- **R13** The ProefBox MUST become a paid tasting box for horeca only (A8, OQ20; replacing the free 5 × 100 g builder built in S6), in two sizes: **Mini Discovery** €15, 400 g, 2 varieties; and **Chef Discovery** €25, 750 g, 4 varieties, both "excl. btw · richtprijs". "ChefBox" stays the name of the monthly formula (R14), so the larger box is not called ChefBox. The request form asks for the business name, lets the visitor pick the box and exactly as many varieties as it holds from the varieties on offer at that moment (`beschikbaar` or `beperkt`), and refuses more or fewer with a reason. The page states the settlement in Anthony's words: the box price is deducted from the next order placed within the month; without an order in the following month, the box is invoiced without that discount. Copy MUST NOT call the box free. (MUST)
- **R14** Horeca (was "Maandelijks") MUST present the vaste-afname arrangement in Anthony's words (personal contact, agreed quantities, individual prices, reserved capacity, agreed delivery moments) and the three monthly formulas, which stay (OQ21): **ChefBox** for restaurants and bistros, **BistroBox** for speciality shops and delicatessens, **ProBox** for large kitchens, hotels and catering. Terms are on request (R8). One "Vraag je formule aan" form asks for formula, business name, rhythm (wekelijks, tweewekelijks, maandelijks), approximate volume and contact details. (MUST)
- **R15** Adopteer MUST present the bucket (€79) and log (€89) options, both incl. VAT (A16), with a request form. Logs exist now (A7), so both options show. Bucket adoption for private customers carries a volume discount (OQ19): 3 to 5 buckets 15%, more than 5 buckets 30%. Logs have no volume discount. (MUST)
- **R15a** Verkooppunten MUST list the sales and pick-up points from the data file: Polderveld (the pick-up point for private customers) and Lekker van Hier (delivery partner with its own pick-up points, for orders on its platform, linked to it; Anthony, 17 Dec), plus the v1 town pages as "Regio's". It carries a "Word verkooppunt of afhaalpunt" form. (MUST)

### Content and claims

- **R16** Nutrition and health copy MUST use only EU-authorised claims (v1 R2a), and every nutrition table MUST have consistent units and a source. Lines such as "bevat antioxidanten en bioactieve stoffen" and "functionele paddenstoelen" are rewritten or dropped, and the change is listed for Anthony. (MUST)
- **R16b** Anthony's internal notes, research citations ("USU+1", "Kew+1", "catalogimages.wiley.com+1"), to-dos and typos left in the product PDFs MUST NOT reach the site. The list is in catalogue.md. Volvaire stays `binnenkort` until Anthony changes its status himself (R23). (MUST)
- **R16c** "Lokaal gekweekt" claims MUST match where a variety is grown. Anthony confirms he grows every variety himself (A13; "Leverancier: La Mycosphère" in the briefs is then presumably the spawn supplier), so "lokaal gekweekt" is allowed on every variety. "In Knokke-Heist" is used for indoor growing only; outdoor varieties say where they grow (Polderveld, the food forest). (MUST)
- **R16a** Latin names MUST be correct per variety. His Select and Exclusive docs (10 Dec) are the source; he confirmed every name in them (OQ22, 17 Dec). Lion Mush and Royal Mush are the same variety (*Hericium erinaceus*); the site uses "Lion Mush", the name in his product copy. (MUST)
- **R16d** Every product page MUST carry a short note in its preparation section that the mushroom must not be eaten raw and must be heated thoroughly (OQ23, 17 Dec: "Alle eetbare paddenstoelen die ik kweek mag je niet rauw eten"). In de keuken carries the same line once. His own warning boxes (Smokey, Volvaire, Chicken) stay. (MUST)

### Animation

- **R17** The checklist note on the audience pages ("Wat chefs écht willen weten" and its siblings) MUST strike each question with a hand-drawn pen line once the section that answers it has been on screen for about 1 s, so the note becomes a checklist of what the visitor has read. Each strike draws once per page load; scrolling back does not undo it. With `prefers-reduced-motion` the line appears without animation at the same moment. Without JavaScript the list shows unstruck. The strike MUST NOT reduce text contrast below WCAG AA. Later "Boodschappenlijstje" bullet lists without answer sections strike when the item itself has been in view for about 1 s. (MUST)
- **R18** Homepage mycelium on load (MUST), Voedselbos roots growing together in view (MUST), and mushrooms scattering from the route map on scroll (SHOULD, dropped first under R19). All respect reduced motion. (MUST / SHOULD)

### Existing pages

- **R21** The audience cards on Voor wie and on the homepage's "Voor wie kweken wij" block MUST use the photos Anthony assigned per audience (chef, grootkeuken, speciaalzaak, thuis). (MUST)
- **R22** Existing pages (Homepage, Zwammen, Chefs, Grootkeukens, Speciaalzaken, Thuis & MushLove, Buitenkweek) MUST carry Anthony's November copy. It is edited only where R16, R16a, R16b or R16c require, and each edit is listed for him. Blocks that show prices or link to pages that do not exist yet go live with the slice that builds those pages, not before. (MUST)

### Quality (carried from v1)

- **R19** v1 R38 (WCAG 2.2 AA) and R39 (performance budgets) apply to every new and changed page. (MUST)
- **R20** The privacy policy MUST mention the `localStorage` pre-order list (what, where, how to clear) and the new form types. (MUST)

### Maintenance by Anthony

- **R23** Each variety's status (`beschikbaar`, `beperkt`, `binnenkort`) and season MUST be editable by Anthony in a Google Sheet he owns (A3). The site reads the sheet only at build time, in a scheduled GitHub Action (daily, plus a manual run), never from the visitor's browser, so no visitor data reaches Google and the privacy policy does not change. Every other field stays in the repo. A sheet value that is not a known status, or a variety missing from the sheet, MUST fail the sync, keep the last good data, and leave the live site unchanged. (MUST)

## Acceptance criteria

- **AC1 (R1)** Given any page, when it loads, then the header shows exactly the seven R1 items in that order.
- **AC2 (R2)** Given each v1 URL from the v1 sitemap, when it is opened, then it lands on its v2 page. Given the v2 `sitemap.xml`, then it contains no v1-only URL.
- **AC3 (R4)** Given a variety with status `binnenkort`, when its tier card and product page render, then both show "binnenkort" (with its start season if set), no price and no pre-order toggle, and the page carries the notify request. It is absent from the pre-order picker and the homepage carousel.
- **AC4 (R6)** Given a consumer page that shows a price, when it renders, then the price includes VAT. Given a professional-only page, then every price is labelled "excl. btw".
- **AC5 (R7)** Given the data file, when the build runs, then each tier's displayed range equals the min and max of its varieties' prices. A hand-typed range in a template fails the build.
- **AC21 (R24)** Given two featured, orderable varieties in each tier, when the homepage renders, then it shows exactly those six, grouped Classic, Select, Exclusive, and a link to /zwammen/.
- **AC22 (R24)** Given a featured variety whose status changes to `binnenkort`, when the build runs, then the homepage shows the next orderable variety of the same tier in its place, never the `binnenkort` one and never one twice.
- **AC23 (R24)** Given a tier with only one orderable variety, when the homepage renders, then that tier shows one variety; given none, it shows none. A tier with more than two featured varieties fails the build.
- **AC6 (R9, R12)** Given a visitor who picks two varieties, a quantity of at least 500 g and how they receive the order (pick-up at Polderveld or personal delivery), when they submit, then a `mailto:` to info@gromush.be opens with all fields in the body, and the page copy contains no promise of automatic confirmation.
- **AC7 (R9)** Given a missing name, email or variety, when they submit, then the form shows an error next to the field and no mail opens.
- **AC8 (R10)** Given a visitor who ticks Solar Mush on Bestel, when they open the Solar Mush product page and come back, then the toggle on the product page shows "op je pre-order" and Solar Mush is still ticked on Bestel. Given they clear the list, then both are cleared.
- **AC9 (R11)** Given a clock set one minute before a round's close, when one minute passes, then the countdown shows the next round without a reload error. Given JS off, then the next close date shows as text.
- **AC10 (R13)** Given Mini Discovery is chosen, when the visitor picks a third variety, then the form refuses it and says the box holds 2. Given Chef Discovery with three varieties, when they submit, then the form asks for a fourth and no mail opens. Given a valid choice with a business name, then the mailto names the business, the box, its price "excl. btw" and the varieties. Only `beschikbaar` and `beperkt` varieties can be picked. The page contains no "gratis".
- **AC11 (R15)** Given Adopteer, when it renders, then the bucket (€79) and log (€89) options both show, each labelled "incl. btw", and the bucket option states 15% off for 3 to 5 buckets and 30% off for more than 5.
- **AC17 (R8)** Given the built site, when it is grepped for "% korting", "winkelmarge" and "vanaf 20 kg", then nothing matches outside Adopteer's own bucket discount.
- **AC18 (R9, R9a)** Given Bestel, when it renders, then it shows both channels, a WhatsApp link to `site.json.whatsapp` and a link to Lekker van Hier (`site.json.lekker_van_hier.url`), and the vaste-afname channel links to Horeca.
- **AC19 (R16d)** Given every product page and In de keuken, when they render, then each contains "niet rauw".
- **AC20 (R23)** Given a sheet with a valid status change for one variety, when the sync runs, then the rebuilt page shows the new status and nothing else changed in `varieties.json`. Given a sheet with an unknown status or a missing variety, when the sync runs, then the Action fails, `varieties.json` and `docs/` are untouched, and the live site is unchanged.
- **AC12 (R16)** Given the built site, when it is grepped for the claim list in `catalogue.md`, then nothing matches.
- **AC13 (R17)** Given Chefs with motion allowed, when the visitor scrolls the section answering "Hoe lang blijven ze vers?" into view for 1 s, then that question, and no unread one, is struck with an animated line. Given reduced motion, then the same question is struck at the same moment without animation. Given JS off, then no question is struck.
- **AC15 (R21)** Given Voor wie and the homepage, when they render, then each audience card shows the image Anthony assigned to it (`images.json` ids listed in the plan).
- **AC16 (R22)** Given an existing page in R22, when its text is compared with Anthony's PDF, then every difference is either in the edit list sent to him or comes from a later slice; no link points to a page that does not exist.
- **AC14 (R19)** Given every new page, when axe and Lighthouse run, then there are 0 serious or critical axe issues and the v1 R39 budgets hold.

## Constraints

As v1 (Dutch, je/jouw, WCAG 2.2 AA, GDPR with no processor, EU 2018/848 organic terms, GitHub Pages under `/gromush-site/`, honesty about imagery, no paid services), plus:

- **Consumer price law:** consumer prices include VAT (R6).
- **Cost:** no new running cost. Each animation and each page counts against Michael's maintenance time, and Anthony mails content changes.
- **Image weight:** Anthony's Drive files are 962 MB of PDFs and PNGs. Every image goes through `tools/images.py`, and nothing is linked from Drive.

## Open questions

Answered by Anthony on 10 Dec 2026 and folded into the requirements: OQ1 (R6), OQ2 (R9, R9a, R11; details in OQ18), OQ3 (R23), OQ4 (R1), OQ5 (R8), OQ6 (P5, out), OQ7 (R15, reversal row), OQ8 (R13; details in OQ20), OQ9 (P10; cooking note in OQ23), OQ9a (R16), OQ11 (R4), OQ15 (R16c), OQ16 and OQ17 (R4, plan S8: his Select and Exclusive docs, one template). OQ10 is partly answered (OQ22). OQ12: the Buitenkweek doc replaces the PDF (OQ24). OQ14 was settled by building S1 first.

OQ18 to OQ24 were answered by Anthony on 17 Dec and folded in: OQ18 (R11), OQ19 (R15), OQ20 (R13), OQ21 (R14), OQ22 (R16a), OQ23 (R16d), OQ24 (content dependencies: the hanging-logs photo). No open questions remain. Two small data points are recorded as decisions below, for Michael to confirm with Anthony in passing.

## Content dependencies (block launch, not PRD approval)

- Corrected catalogue (OQ22), images per variety (in the zips: Classic.zip, SELECT.zip and Exclusive-formule.zip hold one PNG per sales name).
- Buitenkweek block 1: "Hangende boomstammen met oesterzwammen.png" (OQ24; already in `_resources/2026-11-22-mails-anthony/mail/aanpassing-buitenkweek-pagina/`).
- Real pick-up point details for Polderveld and Lekker van Hier (address shown or not, opening times, public link).

## Decisions log

| Date | Decision | Ruled by |
|---|---|---|
| 2026-12-08 | v2 stays a static front end: no CMS, server or paid service; every brief item that needs one is challenged with an FE alternative (P1–P10). | Michael |
| 2026-12-08 | It stays Anthony's site: his reversals of v1 decisions are followed unless they break law or honesty; each is confirmed per row (OQ13). | Michael |
| 2026-12-08 | OQ13: every reversal row is accepted as proposed, including its condition (outdoor rows depend on OQ7). | Michael |
| 2026-12-08 | Pushbacks P1 to P10 accepted as proposed; the front-end alternatives are the requirements. Anthony gets the full list with reasons in `vragen-anthony.md`. | Michael |
| 2026-12-08 | Phase 1 (plan S1 to S6) build started on Michael's instruction ("Start with Phase 1"). Approval fields left for Michael; Phase 2 waits on Anthony's answers. | Michael |
| 2026-12-08 | S3 header: CTA hidden at 900–1279 px (always in the Bestel submenu), hamburger below 1024 px; the R17 shopping list is the audience pages' checklist note. | Claude, under AD26 |
| 2026-12-08 | R17/AC13: a checklist question is struck when its answering section has been read (in view about 1 s), not when the question itself is seen. | Michael |
| 2026-12-08 | Homepage follows Anthony's block order 1–9 (opening, range, wist je dat, route map, kweker, growing, audiences, ProefBox; blocks 2 and 4 slot in with Phase 2). Replaces the v1 R11 order. | Michael ("Is this OUR site, or his?") |
| 2026-12-08 | Blanket origin claims softened before A13: "(lokaal) gekweekt in Knokke-Heist" on Home, Zwammen and every product page becomes "ambachtelijk en vers, rechtstreeks van GroMush in Knokke-Heist". | Michael |
| 2026-12-17 | Anthony's answers (four Google Docs, 10–11 Dec) folded in: R1 submenus, R4 (every variety gets a page; unavailable ones are `binnenkort`), R6 (his prices are excl. VAT), R8 (no public terms), R9/R9a (WhatsApp and Lekker van Hier channels), R13 (paid discovery boxes replace the free builder), R14 (Maandelijks becomes Horeca), R15 (logs exist; prices incl. VAT), R15a, R16c (he grows every variety himself), R23 (Google Sheet for status). Open details are OQ18–OQ24. | Anthony (answers), folded by Claude |
| 2026-12-17 | Newsletter stays out of v2 despite A6: Anthony has no newsletter or mailing tool yet. | Michael |
| 2026-12-17 | R23 Google Sheet sync runs at build time in a GitHub Action, not in the visitor's browser: free, no processor, no privacy change. Adopted because Anthony asked for it (A3) and it needs no CMS or server. | Claude, per "client owns the site"; Michael can overrule |
| 2026-12-17 | R16d "niet rauw eten" note proposed as a safety requirement despite Anthony's unclear answer; goes back to him as OQ23. | Claude |
| 2026-12-17 | gromush.be moves through Anthony's Cloudflare account; handled in its own short spec, not here. | Michael |
| 2026-12-17 | Anthony's answers to OQ18–OQ24 folded in: close days 15 and 30 (R11, no computed delivery date), bucket discount 15% / 30% for private customers (R15), ProefBox horeca only with his settlement rule (R13), ChefBox, BistroBox and ProBox stay (R14), all names confirmed (R16a), raw-eating note on every product (R16d), hanging-logs photo for Buitenkweek block 1. | Anthony (answers), folded by Claude |
| 2026-12-17 | Data defaults, to confirm with Anthony in passing: (1) the larger tasting box is "Chef Discovery", not "ChefBox Discovery", so it does not clash with the ChefBox formula; (2) the site shows "Lion Mush" (his product copy), not "Royal Mush"; (3) "Reishi Mush" (antler form, *G. lucidum*) stays as a product, because he confirmed all names, although his G. lucidum list named only Red Reishi, Black Reishi and Lingzhi; (4) the €75 minimum first order from his 10 Dec ProefBox text is dropped, since his 17 Dec rule names none. | Claude |
| 2026-12-17 | Michael gave the go in chat to build S7 and S8. | Michael |
| 2026-12-17 | Michael: homepage shows 2 featured varieties per tier, chosen by Anthony; initial picks by us, Anthony may change them (R24). | Michael |
| 2026-12-17 | R24 initial picks (Claude, Anthony may change them): Classic Blanco Mush and Prince Mush, Select Azure Mush and King Mush, all `beschikbaar` in his product docs, with photo and complete copy. Every Exclusive variety is `binnenkort` in his 10 Dec doc, so none is featured yet and the homepage shows no Exclusive card until one becomes orderable. Statuses come only from his badges (Classic PDF of 22 Nov, Select and Exclusive docs of 10 Dec); Solar (gele) and Salmon (roze), tropical and not grown in winter (Anthony, 17 Dec chat), are `binnenkort` there too. | Claude |
| 2026-12-17 | S7 catalogue: 39 varieties (Classic 9 from his November PDF, Select 12 and Exclusive 18 from his 10 Dec docs; his "30 soorten" are the Select and Exclusive docs). Merged as one variety each: Royal Mush into Lion Mush, Tasty Mush into Shiitake Mush, Black Pearl Mush into Zwarte Parel Mush (same common name; Select prices carried over from the November overview: € 29, € 25, € 27 excl. btw). Select and Exclusive prices come from the November overviews, since the 10 Dec docs give none; they reproduce his A1 ranges. Status from his badges (no variety is `beperkt`). Forrest Mush keeps his doc's name "Soignes Oyster Mushroom"; Black Reishi's season is "seizoensgebonden" (his availability block) instead of his header's "September – Maart"; Turkey Mush has no season; shelf life only where he states one (Prince, Solar, Salmon, Shiitake). All listed for Anthony in `edits-anthony.md`. | Claude, from Anthony's docs |
| 2026-12-17 | S8: product URLs use the sales name (`/zwammen/azure-mush/`); the six v1 product URLs get a real 301 in `_redirects` (varieties.json `former_slugs`) and no forward page, since the site runs on Cloudflare static assets at gromush.be (plan AD25 updated). His nutrition and research sections are left out of the product pages (R16: no nutrition claim without a sourced table; S14), as are notes addressed to him; each omission is in `edits-anthony.md`. The v1 outdoor lint rules (R23-*) no longer apply to product pages, per the reversal row on Q16/Q17. | Claude |
| 2026-12-17 | Michael approved the v2 PRD and plan in chat ("yes yes I approve, go ahead just build"); status set to in-progress, since S1–S8 and S17 are built. | Michael |
| 2026-12-17 | S9 build choices: (1) Horeca (S12) does not exist yet, so the Bestel submenu is Pre-order, ProefBox, Adopteer (R1), and the vaste-afname channel links to the contact form (chef reason) until a page renders at /bestel/horeca/; the template switches by itself (`has_page`), and AC18's Horeca link is met when S12 ships. (2) The pick-up select offers "Polderveld" and "Een afhaalpunt van Lekker van Hier", typed in forms.json until S13 moves them to points.json. (3) Lekker van Hier links to lekkervanhier.be (the Brugs Transitie Platform's site, checked 17 Dec), to confirm with Anthony. (4) The pre-order list empties once the mailto opens (R10 "until they send"). (5) The countdown has a pause button (WCAG 2.2.2) and its digits are aria-hidden; the close date is the text. (6) Adopteer leaves the Kwekerij footer column for a new Bestel column. | Claude, under the approved plan |
| 2026-12-17 | S10 build choices: (1) tier ranges shown on pages (homepage tier cards, Zwammen overview, Chefs and Speciaalzaken) are derived from the tier's orderable varieties only; a tier with none (Exclusive today) shows "Binnenkort" and no price, so R7 (derived, never typed) and R4 (no price for what cannot be ordered) both hold. AC5 is read that way: today it changes nothing for Classic and Select. (2) Homepage block 2 is a grid of flip cards, not a moving carousel (no autoplay, each card turned by its own button); a tier shows only its featured varieties, so one featured orderable variety shows one card. (3) Homepage block 4 cards show their extra lines without flipping; their "Ontdek" goes to the tier's block on Zwammen until S11 builds the tier pages (`has_page`). (4) Block 9 stays the price-less ProefBox teaser (S17). (5) The R18 map scatter stays on: LCP on / with the flag on is 1.67 s (mobile, Slow 4G, CPU 4x, gzip as on Cloudflare), the same as main without S10 (1.67 s); CLS 0. (6) Chefs' block 4 subscription paragraph waits for Horeca (S12). | Claude, under the approved plan |
| 2026-12-17 | Anthony's answers (17 Dec): the 9 Classic varieties come on top of his 30 Select and Exclusive, 39 in total; shelf life is at most 4 to 5 days at fridge temperature for every variety; Turkey Mush season herfst, late winter, vroege voorjaar; Black Reishi is tropical with no fixed season (his ripeness signal added); Forrest Mush is the Forêt de Soignes-oesterzwam. Lion's missing blocks are on p. 69–72 of his Select product-page PDF, which we have not received yet. | Anthony |
| 2026-12-17 | Anthony: the blauwe oesterzwam is sold as **Azurri Mush**, not Azure Mush. URL `/zwammen/azurri-mush/`; `/zwammen/azure-mush/` and `/zwammen/blauwe-oesterzwam/` 301 to it. | Anthony |
| 2026-12-17 | S11 build choices: (1) the tier pages are /zwammen/classic/, /zwammen/select/ and /zwammen/exclusive/, three page files on one layout, so the S10 links (homepage block 4, Zwammen overview) switch to them by themselves (`has_page`); the Zwammen submenu (header and footer) becomes Alle zwammen, Classic, Select, Exclusive, replacing the six v1 varieties. (2) The plan's `vanaf:` cards are superseded by `binnenkort` (S7): a binnenkort variety shows as a card with its status, no price and no pre-order toggle, and links to its product page's notify request (AC3). (3) Prices on tier pages: consumer price incl. btw first, horeca excl. btw second (R6: read by both). (4) Copy from his November tier PDFs; "formule" becomes "reeks", Select drops the Classic line "Een toegankelijk assortiment voor dagelijks gebruik"; his Exclusive PDF repeats the Select text, so Exclusive shows only its homepage line until he sends his own (question in edits-anthony.md). (5) "Hoe bestel je" and seizoen are shared partials with Zwammen (R5); his blocks 2 to 4 stay on Zwammen only. | Claude, under the approved plan |
| 2026-12-17 | S12 build choices: (1) /bestel/horeca/ carries no price at all: terms on request (R8, A5), and "prijzen excl. btw" is stated in words; whether to add his excl. btw prices per kilo, as on Chefs, is a question for Anthony. (2) His "Tot 15% korting vanaf 20 kg", "Winkelmarge van 30%" are left out; AC17 is the lint rule R8-terms over the whole build (Adopteer excepted), and Horeca is exempt from the v1 R3 price rule because "Volumekorting is mogelijk" is his required line; a test checks the page has no euro amount. (3) The form adds an optional "Weet ik nog niet" formula, municipality and message to R14's fields; ?formule=<name> preselects a formula from its card. (4) Chefs block 4's subscription paragraph is back, worded as vaste afname with the ChefBox formula (the site sells no subscription), linking to Horeca. (5) Horeca joins the Bestel submenu and footer column (R1). | Claude, under the approved plan |
| 2026-12-17 | S13 build choices: (1) `src/data/points.json` holds Polderveld (winkel and afhaalpunt: A4 and his Verkooppunten text) and Lekker van Hier (afhaalpunten, linked through `site.json` `lekker_van_hier`); only his text, no address, opening hours or logo (content dependency; questions in edits-anthony.md). (2) The Verkooppunten submenu is Alle verkooppunten, Polderveld, Lekker van Hier, Regio's (R1), the points as anchors on /verkooppunten/ (`{"from": "points"}`), since the points have no page of their own yet; the five town pages stay under "Regio's" and in the footer. (3) The Bestel pick-up select reads points.json (`options_from: points`). (4) His block 3 "maandelijkse bestelronde" is reworded to both rounds (pre-order every 15 days, Lekker van Hier monthly, A2); block 4 (a monthly subscription through Lekker van Hier) is held back until he names its link. (5) The hub's v1 line "Kook je thuis? Dan haal je hier af." at Westkapelle is dropped, so the site names the same pick-up points everywhere (reversal row Q8); whether Westkapelle is a pick-up point goes to Anthony. (6) Speciaalzaken block 3 gets its "Word verkooppunt" CTA. | Claude, under the approved plan |
| 2026-12-17 | Extra fixes ruled by Michael, built on the S13 branch: (1) Adopteer (R15, AC11): `flags.adopt_logs` on (A7: the logs exist), bucket € 79 and log € 89 each labelled "incl. btw" (A16), bucket discount for private customers 15% for 3 to 5 buckets and 30% for more than 5 (OQ19), no discount on logs; the bucket count goes to 5 and "Meer dan 5"; the aside line "De buitenkweek is gepland voor 2027" is dropped, since logs for sale on the same page contradict it (the Buitenkweek page itself still says "gepland voor 2027" until S14 rewrites it, and so does one Zwammen line). (2) Privacy: the host is Cloudflare (static assets), not GitHub Pages; the site sets no cookies (no Set-Cookie on gromush.be, 17 Dec); Cloudflare processes IP addresses and request data to deliver and secure the site, as processor, under the EU-US Data Privacy Framework; the mailbox placeholder is filled with Google Workspace (MX in the gromush.be spec); the Horeca and Verkooppunt request fields are named. Whether Anthony's Cloudflare account has accepted Cloudflare's customer DPA is for Michael to check. | Michael (ruling), built by Claude |
| 2026-12-17 | Anthony's answers (17 Dec) on ordering, folded into R9, R12, R11, R15a, AC6, AC18: (1) Polderveld is the pick-up point for private customers; Lekker van Hier helps with delivery and transport and has its own pick-up points, for orders on its platform; businesses ("zelfstandigen") get personal delivery. The Bestel form's pick-up field becomes "Afhalen of levering" with "Afhalen bij Polderveld (particulieren)" (from points.json) and "Persoonlijke levering (zelfstandigen en zaken)"; "Een afhaalpunt van Lekker van Hier" is no longer an option. (2) GroMush's link on Lekker van Hier is its webshop filtered on GroMush products, `https://shop.lekkervanhier.be/webshop?CID%5B%5D=5329`, the one `site.json` value. (3) Delivery happens when the harvest is ready and the customer gets a notification; no copy ties delivery to the round close (rounds still close on the 15th and 30th). (4) Minimum order 500 g: quantity options 500 g, 1 kg, Grotere hoeveelheid (Bestel and the contact form's order mode), and the copy says "Minimale bestelling: 500 gram". | Anthony (answers), ruled by Michael, folded by Claude |
| 2026-12-18 | Anthony's mail of 18 Dec: (1) Lion Mush text ends at the same sentence as before; Bestellen, Bewaren and Schoonmaken are "overal hetzelfde", so Lion gets the shared Select wording (no stem sentence: a pruikzwam has none), and the cut-off MushLove line stays out. (2) Black Reishi: indoor growing is the reliable, year-round method (20–29 °C); outdoor only in the warmest summer months; growing becomes binnen + buiten. (3) Reishi, Red Reishi, Black Reishi, Lingzhi and Turkey Tail are sold as dried powder: shelf life 1 to 3 years unopened, cool, dry and dark; his efficacy wording is left out (R16). | Anthony |
