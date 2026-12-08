---
id: SPEC-2026-12-08-site-v2
title: GroMush site v2 (Anthony's November 2026 feedback round)
status: draft            # draft | approved | in-progress | done | superseded
owner: Michael Thomas (Bleu Chaud)
approved_by:
approved_on:
linear:
supersedes: SPEC-2026-10-19-gromush-site (in part; see "Reversals")
---

# GroMush site v2

Source material: Anthony Watteeuw's feedback mail "Feedback - GroMush : website" (22 Nov 2026) and 21 follow-up mails (22 to 24 Nov 2026), one per page, with 20 Google Drive PDFs and zips. Everything is saved in `_resources/2026-11-22-mails-anthony/` (`mail/` per mail, `drive/` the Drive files, `text/` the `pdftotext` output). The variety catalogue extracted from his product PDFs is `catalogue.md` next to this PRD. The v1 spec (`specs/2026-10-19-gromush-site/`) stays the record of the launch build; this PRD changes only what is listed here.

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
| Q16/Q17: outdoor growing is a plan, no forest, no log adoption, no forest imagery | Voedselbos page about a real Polderveld partnership; log adoption €89 "goed voor 2 à 3 jaar oogst"; Exclusive species "beschikbaar vanaf 2027" | Follow the brief **if** the Polderveld partnership and logs exist now (OQ7). If they do not, keep the v1 rule for those pages. |
| Q8: home cooks pick up at Anthony's home address, not on the site | Pick-up at Polderveld and at Lekker van Hier points; Verkooppunten page | Follow the brief. |
| Non-goal: no newsletter (not in v1 at all) | Nieuwsbrief form | Challenged, see P5. |
| Nav and URLs (Zwammen, Voor wie, Ons verhaal, Leveringsregio, Inspiratie, Contact) | Zwammen, Voor wie, Inspiratie, Bestel, Kwekerij, Verkooppunten, Contact; Inspiratie becomes "In de keuken" | Follow the brief, with redirects (R2). |

## Where we push back

These are the parts of the brief that need a CMS, a server, a paid service or ongoing work from someone, or that will not work as written. In each case there is a front-end-only alternative. They are listed openly so Anthony can choose: it stays his site.

**P1. "Pre-order system" as an order system.** The brief and the mockup promise that an order "wordt geregistreerd", that the customer gets "een bevestiging per e-mail" and that orders "worden verzameld" when the countdown stops. A static site can do none of that. It cannot store an order, total the orders of a round, check stock, or send an automatic confirmation.
*Alternative (proposed):* the pre-order page is a form that builds a pre-filled email to info@gromush.be, the same `mailto:` way as every v1 form. The countdown runs in the browser from the round dates (R11). Anthony confirms each order personally, as he does now, and totals them himself. The copy says "Anthony bevestigt je bestelling persoonlijk", not "je ontvangt een bevestiging". If he later wants automatic order collection, the cheapest real step is a free form service that writes to a Google Sheet he owns. That is a third-party processor (GDPR, a DPA, the privacy policy) and outside this PRD.

**P2. Live availability, volumes and "het aanbod van de maand".** The flip-card backs want "volumes", "beschikbaarheid" and a monthly offer. Anything that changes per round needs someone to update it. Without a CMS, that is a change to the repo and a rebuild, each round, and Anthony cannot do it himself.
*Alternative (proposed):* the site shows what changes slowly: tier, price, indoor or outdoor, harvest season, shelf life, and a per-variety status of `beschikbaar`, `beperkt` or `vanaf 2027`. These live in the one data file the build already reads. Anthony mails changes and Michael rebuilds: a five-minute change, not per round. No live stock counts or kilos left. OQ3 asks whether that is enough. If he insists on updating it himself, the option is a Google Sheet that a scheduled GitHub Action reads at build time. That costs nothing and makes no visitor-side request to Google, but it is a new moving part: a plan decision, only if asked for.

**P3. Subscriptions and partner plans with monthly commitments.** ChefBox, BistroBox and ProBox carry a "maandelijks afname-engagement". The site cannot run a subscription: no billing, no recurring orders, no account.
*Alternative (proposed):* each plan has a "Vraag je partnerformule aan" request form (R14). The commitment, rhythm and prices are agreed by mail or phone, outside the site.

**P4. Adoption with "regelmatige foto's & video's".** This is fine as a promise, as long as the updates go by mail or WhatsApp. A "volg de groei online" page per adopter would need accounts and uploads, which is the v1 non-goal "no live tracker", and it stays out.

**P5. Newsletter.** A real newsletter needs a mailing tool with double opt-in, unsubscribe links and a consent record (GDPR). The free tiers (Brevo, MailerLite) are third-party processors, against the v1 "no third-party service" rule, and someone has to write the newsletters.
*Options:* (a) drop the form until Anthony actually plans to send one (recommended); or (b) a `mailto:` "zet me op de lijst" request with explicit consent text, a manual list in Anthony's mailbox and manual unsubscribe. That is legal but clumsy, and it breaks down past a few dozen people. OQ6.

**P6. Selection that persists across pages.** The pre-order brief wants the chosen varieties to stay ticked when the visitor goes to a product page and comes back. That is fine in the front end: `localStorage` in the visitor's own browser, nothing sent anywhere. It is strictly necessary for a service the visitor asked for, so no consent banner (ePrivacy art. 5(3) exemption). It is noted here because it adds the site's first stored state, and the privacy policy gets one line about it (R20).

**P7. The "pen strike-through when read" animation.** The site cannot know what someone has read, only what has scrolled into view. The proposal is to strike each item when it has been fully in view for about a second, in order, once per page load. With reduced motion the strike lines are drawn at once with no animation. Fine, cheap, and built first because it does not depend on anything else (R17).

**P8. Animations elsewhere.** The brief asks for three more: mycelium spreading on page load on the homepage ("géén scroll animatie"), mushrooms scattering out of the route map while scrolling, and roots growing towards each other on Voedselbos. All are front end and all are possible, but each costs performance budget and build time. Proposed: mycelium on load (reuse the v1 hero generator) and the Voedselbos roots as a one-time in-view SVG draw, both MUST. The map scatter is a SHOULD that is dropped first if the homepage misses its performance budget (R18).

**P9. Range claims that are not true yet.** About half the catalogue is outdoor growing "beschikbaar vanaf 2027", and the whole Exclusive tier is outdoor. Exclusive would then be a page of nothing orderable at prices up to €75/kg. The brief's homepage says "Alle beschikbare (seizoens) paddenstoelen", which the site may not claim for varieties that do not exist yet (v1 honesty rule, and consumer law on misleading offers). Proposed: R4 below.

**P10. Health and nutrition copy.** Lekker gezond and Inspiratie say paddenstoelen contain "antioxidanten en bioactieve stoffen" and compare nutrition with meat. Reishi, Lingzhi and Turkey Tail (Trametes) are known as functional or medicinal mushrooms, and the copy leans that way ("fascinerende functionele paddenstoelen"). Under EU Regulation 1924/2006 only authorised claims are allowed, even on consumer pages: this is the v1 R2a rule. The nutrition tables also contradict each other (catalogue.md, contradictions). Proposed: R16. Separately, whether Reishi, Lingzhi and Trametes may be sold as fresh food in Belgium at all is a question for the FAVV (food safety agency) or Anthony's own advisor, not for the website (OQ9).

## Users and context

Unchanged from v1 (chefs, large kitchens, speciality shops, home cooks and the MushLove community, search visitors, Anthony), plus:

- **Pick-up and sales-point partners.** Shops, farm shops and local businesses that might stock GroMush or act as a pick-up point. They come through Verkooppunten.
- **Lekker van Hier customers.** Lekker van Hier is a local distribution platform with its own monthly order round and pick-up points. Some orders go through them (OQ2).

## Scope

- New navigation and URL structure, with redirects from v1 URLs.
- A variety catalogue of about 40 varieties in the build's data source. Each variety has a sales name, a common name, a Latin name, a tier, indoor or outdoor growing, a price per kilo, a status, a season and a shelf life. Classic, Select and Exclusive tier pages are generated from it.
- Product pages per variety from one template, for **orderable** varieties only (R4).
- Updated copy on Homepage, Zwammen, Voor wie (new photos per audience), Chefs, Grootkeukens, Speciaalzaken, Community (Thuis & MushLove), Buitenkweek, and Inspiratie, which becomes "In de keuken".
- New pages: Bestel (pre-order), Maandelijks (partner plans), Adopteer, Verkooppunten, Lekker gezond, De paddenstoel, Voedselbos, Classic, Select, Exclusive.
- Forms, all `mailto:` like v1: Pre-order, Partnerformule (abonnement), Adopteer, Verkooppunt or afhaalpunt, Proefbox (now a builder of up to 5 × 100 g), Contact. Newsletter only if OQ6 says so.
- A pre-order countdown computed in the browser from a round schedule in the data file.
- Animations: pen strike-through on shopping lists, mycelium on load (homepage), Voedselbos roots, map scatter (SHOULD).

## Non-goals

- No CMS, database, server-side code, accounts, cart with checkout, or online payment. Unchanged from v1.
- No automatic order registration, order totals or confirmation emails (P1).
- No live stock or volume counters (P2).
- No subscription billing or recurring orders (P3).
- No per-adopter growth tracker pages (P4).
- No newsletter tool, unless OQ6 rules otherwise (P5).
- No analytics, tracking or social embeds. Unchanged.
- No product pages or order options for varieties that are not orderable now (R4).
- No French or English. No launch on gromush.be: that is still a separate PRD (v1 Q21).

## Requirements

### Structure and navigation

- **R1** The main navigation MUST be (the v1 build check of at most six items is raised to seven): Zwammen · Voor wie · Inspiratie · Bestel · Kwekerij · Verkooppunten · Contact, with submenus as in `sitemap.md` (to be written with the plan, from OQ4). (MUST)
- **R2** Every v1 URL that moves MUST redirect to its v2 page (meta refresh plus canonical, since GitHub Pages has no server redirects), and the sitemap MUST list only v2 URLs. (MUST)
- **R3** The current Inspiratie page MUST become "In de keuken" with its recipes intact. "Inspiratie" becomes a hub page with Anthony's new copy: Lekker gezond, In de keuken, Onze soorten, Het verborgen leven, Voedselbos, Community. (MUST)

### Range, tiers and prices

- **R4** Each variety MUST carry a status: `beschikbaar`, `beperkt` or `vanaf 2027` (or another start date). This follows Anthony's own BESCHIKBAAR / NIET BESCHIKBAAR badges in the product PDFs: all 18 Exclusive varieties and the Classic Indi, Pearl and King Pearl are NIET BESCHIKBAAR there. Only `beschikbaar` and `beperkt` varieties can be picked in the pre-order, get a product page and appear in the homepage carousel. `vanaf 2027` varieties appear on tier pages and Voedselbos as non-clickable cards labelled with their start date and no price. (MUST)
- **R5** Each tier page (Classic, Select, Exclusive) MUST list its varieties from the data file, with Anthony's tier copy and the shared "Hoe bestel je" and seizoen blocks. (MUST)
- **R6** Every price shown MUST be per kilo, and on pages aimed at consumers it MUST include VAT. Belgian law (WER Book VI) requires the total price for consumers. Prices "exclusief btw" may appear only on pages that address professionals only (Chefs, Grootkeukens, Speciaalzaken, Maandelijks), labelled "excl. btw". (MUST)
- **R7** Tier price ranges MUST be derived from the variety prices in the data file, never typed in separately, so they cannot contradict each other again (catalogue.md, contradictions). (MUST)
- **R8** Partner-plan conditions ("tot 15% korting vanaf 20 kg / maand", "winkelmarge van 30%", "prijsafspraken op maat") MUST appear only on Maandelijks, as Anthony wrote them, once OQ5 confirms them. (MUST)

### Ordering

- **R9** The Bestel page MUST let a visitor pick varieties grouped by tier. Each variety links to its product page. For each round the visitor gives an approximate total quantity, a pick-up point (from the Verkooppunten list), name, email, optional phone and an optional message. On submit their mail app opens a pre-filled mail to info@gromush.be. (MUST)
- **R10** The variety selection MUST persist in the visitor's browser (`localStorage`) across pages and visits until they send or clear it. Every product page MUST have a "Zet op mijn pre-order" toggle that shows the current state. (MUST)
- **R11** The Bestel page and the "Hoe bestel je" block MUST show a countdown to the close of the current round and the delivery date, computed in the browser from the round rule in the data file (OQ2). After a round closes, the countdown MUST roll over to the next round without a rebuild. Without JavaScript it shows the next close date as text. (MUST)
- **R12** Order copy MUST NOT promise automatic confirmation or registration. It MUST say that Anthony confirms personally and how payment works (bank transfer or cash, as in v1). (MUST)

### Other conversion

- **R12a** Product pages for unavailable varieties replace Anthony's "BRENG ME OP DE HOOGTE" and "RESERVEER" buttons with a `mailto:` "Laat me weten wanneer ze er zijn" request, like the v1 Buitenkweek interest form: no stored list. (MUST)
- **R13** Proefbox MUST become a builder: 100 g steps per variety from Anthony's list, up to 500 g in total. The form refuses more and says why. (MUST)
- **R14** Maandelijks MUST present ChefBox, BistroBox and ProBox with Anthony's copy, and a "Vraag je partnerformule aan" form with plan, rhythm (wekelijks, tweewekelijks, maandelijks), business name and contact details. (MUST)
- **R15** Adopteer MUST present the bucket (€79) and log (€89) options with the volume discounts, and a request form. The log option appears only if OQ7 confirms logs exist. (MUST)
- **R15a** Verkooppunten MUST list the pick-up and sales points from the data file (Polderveld and Lekker van Hier for now, linked if they have a public page) and carry a "Word verkooppunt of afhaalpunt" form. (MUST)

### Content and claims

- **R16** Nutrition and health copy MUST use only EU-authorised claims (v1 R2a), and every nutrition table MUST have consistent units and a source. Lines such as "bevat antioxidanten en bioactieve stoffen" and "functionele paddenstoelen" are rewritten or dropped, and the change is listed for Anthony. (MUST)
- **R16b** Anthony's internal notes, research citations ("USU+1", "Kew+1", "catalogimages.wiley.com+1"), to-dos and typos left in the product PDFs MUST NOT reach the site. The list is in catalogue.md. Volvaire ("zou ik voorlopig niet als regulier culinair product aanbieden") is not offered for sale until he says otherwise. (MUST)
- **R16c** "Lokaal gekweekt" and "in Knokke-Heist gekweekt" MUST appear only on varieties GroMush grows itself. Prince, Alba, Florida and Mustang name La Mycosphère as supplier, and Anthony himself notes not to call Prince locally grown (OQ15). (MUST)
- **R16a** Latin names MUST be correct per variety. Errors found in the briefs are corrected and listed for Anthony (catalogue.md). (MUST)

### Animation

- **R17** The checklist note on the audience pages ("Wat chefs écht willen weten" and its siblings) MUST strike each question with a hand-drawn pen line once the section that answers it has been on screen for about 1 s, so the note becomes a checklist of what the visitor has read. Each strike draws once per page load; scrolling back does not undo it. With `prefers-reduced-motion` the line appears without animation at the same moment. Without JavaScript the list shows unstruck. The strike MUST NOT reduce text contrast below WCAG AA. Later "Boodschappenlijstje" bullet lists without answer sections strike when the item itself has been in view for about 1 s. (MUST)
- **R18** Homepage mycelium on load (MUST), Voedselbos roots growing together in view (MUST), and mushrooms scattering from the route map on scroll (SHOULD, dropped first under R19). All respect reduced motion. (MUST / SHOULD)

### Existing pages

- **R21** The audience cards on Voor wie and on the homepage's "Voor wie kweken wij" block MUST use the photos Anthony assigned per audience (chef, grootkeuken, speciaalzaak, thuis). (MUST)
- **R22** Existing pages (Homepage, Zwammen, Chefs, Grootkeukens, Speciaalzaken, Thuis & MushLove, Buitenkweek) MUST carry Anthony's November copy. It is edited only where R16, R16a, R16b or R16c require, and each edit is listed for him. Blocks that show prices or link to pages that do not exist yet go live with the slice that builds those pages, not before. (MUST)

### Quality (carried from v1)

- **R19** v1 R38 (WCAG 2.2 AA) and R39 (performance budgets) apply to every new and changed page. (MUST)
- **R20** The privacy policy MUST mention the `localStorage` pre-order list (what, where, how to clear) and the new form types. (MUST)

## Acceptance criteria

- **AC1 (R1)** Given any page, when it loads, then the header shows exactly the seven R1 items in that order.
- **AC2 (R2)** Given each v1 URL from the v1 sitemap, when it is opened, then it lands on its v2 page. Given the v2 `sitemap.xml`, then it contains no v1-only URL.
- **AC3 (R4)** Given a variety with status `vanaf 2027`, when its tier page renders, then its card has no link, no price and shows "vanaf 2027". It is absent from the pre-order picker and the homepage carousel, and no product page exists for it.
- **AC4 (R6)** Given a consumer page that shows a price, when it renders, then the price includes VAT. Given a professional-only page, then every price is labelled "excl. btw".
- **AC5 (R7)** Given the data file, when the build runs, then each tier's displayed range equals the min and max of its varieties' prices. A hand-typed range in a template fails the build.
- **AC6 (R9, R12)** Given a visitor who picks two varieties, a quantity and a pick-up point, when they submit, then a `mailto:` to info@gromush.be opens with all fields in the body, and the page copy contains no promise of automatic confirmation.
- **AC7 (R9)** Given a missing name, email or variety, when they submit, then the form shows an error next to the field and no mail opens.
- **AC8 (R10)** Given a visitor who ticks Solar Mush on Bestel, when they open the Solar Mush product page and come back, then the toggle on the product page shows "op je pre-order" and Solar Mush is still ticked on Bestel. Given they clear the list, then both are cleared.
- **AC9 (R11)** Given a clock set one minute before a round's close, when one minute passes, then the countdown shows the next round without a reload error. Given JS off, then the next close date shows as text.
- **AC10 (R13)** Given four varieties at 100 g each, when the visitor adds a fifth at 200 g, then the form refuses it and says the maximum is 500 g.
- **AC11 (R15)** Given OQ7 answered "no logs yet", when Adopteer renders, then only the bucket option shows.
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

For Anthony (Michael relays):

- **OQ1 Prices.** The briefs give three different sets of tier ranges. Homepage, Inspiratie and Chef say 21–25 / 25–29 / 29–75 €/kg. Zwammen and the tier pages say 15–19 / 21–25 / 27–35 €/kg, plus a fourth "SELECT" at 40–65 €/kg in "vier formules". None of these match the per-variety prices (for example, Classic varieties are €21–25, not €15–19). Which prices are right, are they excl. btw, and is there a fourth tier (name?) or three?
- **OQ2 Order rhythm.** Zwammen says "iedere 15 dagen, twee keer per maand". Chef says "tussen de 1ste en 15de van elke maand", one round a month. Verkooppunten says "maandelijkse bestelronde" via Lekker van Hier. Which one, and when is delivery after a round closes? Do pre-orders go to Anthony (our form) or through the Lekker van Hier platform (then we link there)?
- **OQ3 Availability.** Is a per-variety status (beschikbaar, beperkt, vanaf 2027) plus season enough, with changes mailed to Michael? Or does he need to change it himself every round (P2)?
- **OQ4 Navigation.** What goes under "Kwekerij" (De kweker, Binnenkweek, Buitenkweek, Voedselbos, Adopteer?) and under "Bestel" (Pre-order, Maandelijks, Proefbox?)? Do the Leveringsregio town pages stay as they are, under Verkooppunten?
- **OQ5 Partner terms.** May "tot 15% korting vanaf 20 kg / maand" and "winkelmarge van 30%" be public? Shop customers can read them too.
- **OQ6 Newsletter.** Will he actually send one, and how often? If not, drop the form (P5).
- **OQ7 Outdoor.** Do the Polderveld partnership and inoculated logs exist now, or from 2027? This decides the log adoption, Voedselbos as a current or a planned page, and whether forest imagery may be shown as GroMush's.
- **OQ8 Proefbox.** Is the builder box still free? Professionals only, or anyone?
- **OQ9a "Bron van" claims.** Classic pages say "bron van plantaardige eiwitten" and "bron van voedingsvezels", but on his own figures (3.31 g protein, 2.3 g fibre per 100 g) neither meets the EU thresholds. These go (R16). The Exclusive pages' "Medical Mushrooms-collectie" label and the PSK/PSP extract mentions also go, despite his "geen medische claims" disclaimer.
- **OQ9 Food-safety check (his, not ours).** Are Reishi, Lingzhi, Turkey Tail (Trametes), Black Morel and Chicken (Zwavelzwam) cleared for sale as fresh food (FAVV)? Morels and Zwavelzwam are not to be eaten raw. Does he want a preparation note on those product pages?
- **OQ10 Sales names.** The briefs reuse names and mix up species (see catalogue.md, for example Vin Blanc twice, Royal Mush as "Pruikzwam" with an oyster's Latin name, Pearl and King Pearl both "Polder oesterzwam"). He confirms the corrected table.
- **OQ11 Exclusive tier.** If every Exclusive variety is "vanaf 2027", does the Exclusive page go live now as a "binnenkort" page, or wait?
- **OQ12 Photos.** "Voor wie" and "Over wie" sent the same PDF and images. Same request twice, or is something missing? `Buitenkweek pagina.pdf` (14.5 MB) could not be downloaded through the mail tool; he resends it, or Michael saves it from the mail by hand.

- **OQ15 Bought-in varieties.** Prince, Alba, Florida and Mustang name La Mycosphère as supplier, Blanco names GroMush, Knokke-Heist. Which varieties does he grow himself, and which does he resell? This decides where "lokaal gekweekt" may appear (R16c) and is a consumer-law point (misleading origin), not a style one.
- **OQ16 Select and Exclusive copy.** Select has no product pages at all (overview cards only, no season or shelf life), and the "Exclusive" overview PDF is a copy of the Select intro. Does he send Select product pages and an Exclusive intro, or do we write them from the catalogue for his approval?
- **OQ17 Product page template.** Classic product pages use three different layouts, Exclusive one 17-block layout. Proposed: one template for all, from the Exclusive structure. Fine?

For Michael:

- **OQ14** Build order: the pen animation (R17) can go first as its own slice after plan approval, since it depends on nothing. Or as a pre-approval quick fix?

## Content dependencies (block launch, not PRD approval)

- Corrected catalogue (OQ1, OQ10), images per variety (in the zips: Classic.zip, SELECT.zip and Exclusive-formule.zip hold one PNG per sales name).
- Buitenkweek PDF (OQ12).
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
