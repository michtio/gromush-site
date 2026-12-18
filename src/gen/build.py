"""GroMush static build: src/data/*.json + src/templates/** -> docs/ (plan AD1-AD5).

Run from the repo root: python3 -I build.py [--base /gromush-site/] [--out docs]
"""
import argparse
import json
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

from . import hyphae, levering, seo
from .picture import render as render_picture
from .template import AttrDict, Environment, Markup, TemplateError, escape, wrap

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "src" / "data"
TEMPLATES = ROOT / "src" / "templates"
STATIC = ROOT / "src" / "static"

# R1: any spelling of the brand other than "GroMush" (lowercase "gromush" is the domain and handle)
BRAND = re.compile(r"(?i)\bgro[\s_-]?mush")
PAGE_PATH = re.compile(r"^/(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*$")  # R8 + AD5: lowercase slugs, trailing slash
DEV_PREFIX = "/_dev/"  # internal reference pages (components page): noindex, never in nav or sitemap
DATA_FILES = ("site", "flags", "varieties", "towns", "audiences", "recipes", "forms", "images", "nav", "wip",
              "redirects", "points", "nutrition")
POINT_KEYS = ("slug", "name", "kind", "title", "text")  # v2 S13, R15a: a sales or pick-up point in points.json
NAV_MAX_ITEMS = 7                      # v2 R1 (was v1 R6: six): at most seven items plus the ProefBox CTA
NAV_CTA_LABEL = "ProefBox"             # R5: the header CTA, word for word (v2 S17, R13: the box is paid, never "free")
CHEFBOX = re.compile(r"(?i)chef[\s_-]*box")  # R5/AC7: never labels the ProefBox
FREE = re.compile(r"(?i)\b(?:gratis|kosteloos|free)\b")  # v2 R13: the ProefBox is paid
BOX_KEYS = ("slug", "name", "price_excl_vat", "grams", "varieties")  # v2 AD28: a ProefBox in forms.json
# v2 AD21: the catalogue in varieties.json. Every variety has VARIETY_KEYS; status_note, shelf_life, featured (v2 R24:
# shown on the homepage, at most two per tier) and former_slugs (v1 URLs under /zwammen/ that 301 to it) are optional. The six v1 varieties also keep their v1 fields (LEGACY_KEYS)
# for the blocks that still show the v1 range (homepage ring, Zwammen grid, nav, audience pages, recipes), marked
# in_range true, until S10 and S11 move those blocks to the catalogue. Product copy: src/data/copy/<slug>.json.
TIERS = ("classic", "select", "exclusive")
STATUSES = ("beschikbaar", "beperkt", "binnenkort")       # v2 R4
ORDERABLE = ("beschikbaar", "beperkt")                    # v2 R4: show a price, can be picked
GROWING = ("binnen", "buiten")
VARIETY_KEYS = ("slug", "sales_name", "common_name", "latin", "tier", "growing", "price_kg_excl", "status", "season",
                "image")
LEGACY_KEYS = ("key", "name", "taste_words", "taste_sentence", "in_range", "nav_order")
COPY_DIR = "copy"
COPY_BLOCKS = ("p", "h", "ul", "ol", "facts", "table", "big", "tip", "note", "warning")
# v2 R7, AC5: a price range typed into a template ("€ 21–25", "21-25 €/kg", "€21 - €25"); ranges come from tier_range()
HAND_RANGE = re.compile(r"(?:€|&euro;)\s*\d+(?:[.,]\d+)?\s*(?:[–—-]|&ndash;|tot)\s*(?:€|&euro;)?\s*\d"
                        r"|\d+(?:[.,]\d+)?\s*(?:[–—-]|&ndash;|tot)\s*\d+(?:[.,]\d+)?\s*(?:€|&euro;|euro\b)", re.I)


class BuildError(Exception):
    pass


# ---------- data ----------
def load_data(data_dir=DATA):
    data = AttrDict()
    for name in DATA_FILES:
        path = Path(data_dir) / f"{name}.json"
        try:
            data[name] = wrap(json.loads(path.read_text(encoding="utf-8")))
        except FileNotFoundError:
            raise BuildError(f"missing data file: {path}") from None
        except json.JSONDecodeError as exc:
            raise BuildError(f"{path.name}: invalid JSON: {exc}") from None
    data["product_copy"] = load_copy(Path(data_dir) / COPY_DIR)
    validate(data)
    return data


def load_copy(copy_dir):
    """src/data/copy/<slug>.json: the product page copy per variety (v2 S8; format in copy/_schema.md)."""
    out = AttrDict()
    for path in sorted(Path(copy_dir).glob("*.json")):
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise BuildError(f"copy/{path.name}: invalid JSON: {exc}") from None
        value["intro"] = [{"p": b} if isinstance(b, str) else b for b in value.get("intro", [])]
        value.setdefault("sections", [])
        out[path.stem] = wrap(value)
    return out


def brand_hits(text):
    return [m.group(0) for m in BRAND.finditer(text) if m.group(0) not in ("GroMush", "gromush")]


def _strings(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)
    elif isinstance(value, str):
        yield value


def validate(data):
    problems = []
    for name in DATA_FILES + ("product_copy",):
        for s in _strings(data[name]):
            for hit in brand_hits(s):
                problems.append(f"{name}.json: brand written as {hit!r} (R1: always 'GroMush')")
    for key, value in data.flags.items():
        if not isinstance(value, bool):
            problems.append(f"flags.json: {key} must be true or false")
    for key in ("certified_organic", "startup_phase", "show_future_species", "phone_published", "adopt_logs"):
        if key not in data.flags:
            problems.append(f"flags.json: missing {key}")
    problems += validate_varieties(data)
    if problems:  # the checks below read the catalogue fields
        raise BuildError("data problems:\n  " + "\n  ".join(problems))
    for t in data.towns.towns:
        if not PAGE_PATH.match(f"/{t.slug}/"):
            problems.append(f"towns.json: slug {t.slug!r} is not a lowercase slug (R8)")
    problems += validate_nav(data.nav)
    problems += validate_points(data)
    problems += validate_nutrition(data.nutrition)
    if "promo" in data.site and CHEFBOX.search(" ".join(_strings(data.site.promo))):
        problems.append("site.json: the ProefBox promo must not say ChefBox (R5)")
    if "promo" in data.site and FREE.search(" ".join(_strings(data.site.promo))):
        problems.append("site.json: the ProefBox promo must not call the box free (v2 R13)")
    problems += validate_boxes(data)
    problems += validate_rounds(data.site.get("order_rounds"))
    base = data.site.base
    if not (base.startswith("/") and base.endswith("/")):
        problems.append("site.json: base must start and end with '/'")
    if problems:
        raise BuildError("data problems:\n  " + "\n  ".join(problems))


def validate_varieties(data):
    """v2 AD21, R4, R16a: every catalogue field present and well-formed, unique slugs and former slugs, a known
    image and a copy file per variety; the v1 fields on the varieties still shown in the v1 range blocks."""
    problems, seen, former = [], set(), set()
    images = {img.id for img in data.images.images}
    for v in data.varieties:
        slug = v.get("slug", "?")
        missing = [k for k in VARIETY_KEYS if k not in v]
        if missing:
            problems.append(f"varieties.json: {slug} misses {', '.join(missing)} (v2 AD21)")
            continue
        if not PAGE_PATH.match(f"/{slug}/"):
            problems.append(f"varieties.json: slug {slug!r} is not a lowercase slug (R8)")
        if slug in seen:
            problems.append(f"varieties.json: duplicate slug {slug}")
        seen.add(slug)
        for k in ("sales_name", "common_name", "latin"):
            if not isinstance(v[k], str) or not v[k].strip():
                problems.append(f"varieties.json: {slug} {k} must be a non-empty string")
        if v.tier not in TIERS:
            problems.append(f"varieties.json: {slug} tier {v.tier!r} is not one of {', '.join(TIERS)}")
        if v.status not in STATUSES:
            problems.append(f"varieties.json: {slug} status {v.status!r} is not one of {', '.join(STATUSES)} (v2 R4)")
        if not v.growing or any(g not in GROWING for g in v.growing):
            problems.append(f"varieties.json: {slug} growing must list binnen and/or buiten")
        price = v.price_kg_excl
        if not isinstance(price, int) or isinstance(price, bool) or price <= 0:
            problems.append(f"varieties.json: {slug} price_kg_excl must be a positive whole number of euro (v2 AD21)")
        if not isinstance(v.season, dict) or any(k not in GROWING or not isinstance(t, str) for k, t in v.season.items()):
            problems.append(f"varieties.json: {slug} season holds binnen and/or buiten strings")
        if v.image not in images:
            problems.append(f"varieties.json: {slug} image {v.image!r} is not in images.json")
        if slug not in data.product_copy:
            problems.append(f"varieties.json: {slug} has no product copy (src/data/copy/{slug}.json)")
        if "featured" in v and not isinstance(v.featured, bool):
            problems.append(f"varieties.json: {slug} featured must be true or false (v2 R24)")
        for old in v.get("former_slugs", []):
            if not PAGE_PATH.match(f"/{old}/") or old in former:
                problems.append(f"varieties.json: {slug} former slug {old!r} is not a unique lowercase slug")
            former.add(old)
        if v.get("in_range"):
            problems += [f"varieties.json: {slug} misses {k} (shown in the v1 range blocks)" for k in LEGACY_KEYS
                         if k not in v]
            if len(v.get("taste_words", [])) != 3:
                problems.append(f"varieties.json: {slug} needs exactly three taste words (R4)")
    for tier in TIERS:
        featured = [v.get("slug") for v in data.varieties if v.get("tier") == tier and v.get("featured")]
        if len(featured) > FEATURED_PER_TIER:
            problems.append(f"varieties.json: {tier} has {len(featured)} featured varieties ({', '.join(featured)}); "
                            f"at most {FEATURED_PER_TIER} (v2 R24)")
    problems += [f"varieties.json: former slug {s!r} is also a current slug" for s in sorted(former & seen)]
    problems += [f"copy/{slug}.json: no variety with that slug" for slug in data.product_copy if slug not in seen]
    for slug, copy in data.product_copy.items():
        for sec in copy.get("sections", []):
            for block in sec.get("blocks", []):
                if len(block) != 1 or next(iter(block)) not in COPY_BLOCKS:
                    problems.append(f"copy/{slug}.json: unknown block {sorted(block)} in {sec.get('title')!r}")
    return problems


def validate_points(data):
    """v2 S13 (R15a, R9): points.json: every field present, unique lowercase slugs (they are the anchors on
    /verkooppunten/), unique pick-up labels (the Bestel select), a known images.json id and a known site.json link,
    and at least one pick-up point (R9: the pre-order needs one)."""
    problems, slugs, labels = [], set(), set()
    images = {img.id for img in data.images.images}
    for pt in data.points.get("points", []):
        missing = [k for k in POINT_KEYS if k not in pt]
        if missing:
            problems.append(f"points.json: {pt.get('slug', '?')} misses {', '.join(missing)} (v2 S13)")
            continue
        if not PAGE_PATH.match(f"/{pt.slug}/") or pt.slug in slugs:
            problems.append(f"points.json: slug {pt.slug!r} is not a unique lowercase slug")
        slugs.add(pt.slug)
        if not isinstance(pt.text, list) or not all(isinstance(x, str) and x.strip() for x in pt.text):
            problems.append(f"points.json: {pt.slug} text must be a list of paragraphs")
        if "pickup_label" in pt:
            if pt.pickup_label in labels:
                problems.append(f"points.json: pick-up label {pt.pickup_label!r} twice")
            labels.add(pt.pickup_label)
        if "image" in pt and pt.image not in images:
            problems.append(f"points.json: {pt.slug} image {pt.image!r} is not in images.json")
        if "link" in pt and not ("url" in data.site.get(pt.link, {}) and "name" in data.site.get(pt.link, {})):
            problems.append(f"points.json: {pt.slug} link {pt.link!r} is not a site.json entry with name and url")
    if not labels:
        problems.append("points.json: no pick-up point (pickup_label) for the Bestel pre-order (v2 R9)")
    return problems


def validate_nutrition(nutrition):
    """v2 R16 (S14): nutrition.json: one allowed unit per nutrient, every food with its source record (FDC id and
    description) and numeric values, every table a caption, a rounding line and known foods and nutrients, and a value
    for every cell. The one source of every nutrition table on the site (partials/nutrition_table.html)."""
    problems = []
    if not str(nutrition.get("source", "")).strip():
        problems.append("nutrition.json: missing source (v2 R16)")
    units = nutrition.get("units", [])
    nutrients, foods = nutrition.get("nutrients", {}), nutrition.get("foods", {})
    for key, n in nutrients.items():
        if n.get("unit") not in units or not str(n.get("label", "")).strip():
            problems.append(f"nutrition.json: nutrient {key} needs a label and one of the units {', '.join(units)} (v2 R16)")
    for key, f in foods.items():
        if not isinstance(f.get("fdc"), int) or not str(f.get("fdc_name", "")).strip() or not str(f.get("name", "")).strip():
            problems.append(f"nutrition.json: food {key} needs a name, an fdc id and an fdc_name (its source, v2 R16)")
        for nk, value in f.get("values", {}).items():
            if nk not in nutrients:
                problems.append(f"nutrition.json: food {key} has a value for unknown nutrient {nk}")
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
                problems.append(f"nutrition.json: food {key} {nk} must be a number of 0 or more")
    for key, t in nutrition.get("tables", {}).items():
        if not str(t.get("caption", "")).strip() or not str(t.get("rounding", "")).strip():
            problems.append(f"nutrition.json: table {key} needs a caption and a rounding line")
        for fk in t.get("foods", []):
            if fk not in foods:
                problems.append(f"nutrition.json: table {key} names unknown food {fk}")
                continue
            for nk in t.get("nutrients", []):
                if nk not in nutrients:
                    problems.append(f"nutrition.json: table {key} names unknown nutrient {nk}")
                elif nk not in foods[fk].get("values", {}):
                    problems.append(f"nutrition.json: table {key}: {fk} has no value for {nk}")
        if not t.get("foods") or not t.get("nutrients"):
            problems.append(f"nutrition.json: table {key} needs foods and nutrients")
    return problems


def nl_number(value):
    """A nutrition value in Belgian notation as written in nutrition.json: 3.3 -> '3,3', 20.0 -> '20,0', 33 -> '33'."""
    return str(value).replace(".", ",")


def nutrition_helper(nutrition):
    """Template global nutrition('home'): one table of nutrition.json ready to render (v2 R16): caption, the food
    names (columns), rows of (label with unit, [values]) and the source line naming every food's FDC record."""
    def table(key):
        t = nutrition.tables[key]
        foods = [nutrition.foods[f] for f in t.foods]
        rows = [(f"{nutrition.nutrients[n].label} ({nutrition.nutrients[n].unit})", [nl_number(f["values"][n]) for f in foods])
                for n in t.nutrients]
        refs = "; ".join(f"{f.fdc_name} (FDC {f.fdc})" for f in foods)
        return AttrDict(caption=t.caption, foods=[f.name for f in foods], rows=rows,
                        source=f"Bron: {nutrition.source}: {refs}. {t.rounding}")
    return table


def validate_boxes(data):
    """v2 R13, AD28: the ProefBox boxes in forms.json "proefbox" "boxes": every field present, a positive price,
    grams and variety count, unique slugs, and no box that holds more varieties than are on offer."""
    form = data.forms.forms.get("proefbox")
    if not form or "boxes" not in form:
        return []
    problems, slugs = [], set()
    offered = len(on_offer(data.varieties))
    for box in form.boxes.get("items", []):
        missing = [k for k in BOX_KEYS if k not in box]
        if missing:
            problems.append(f"forms.json: ProefBox {box.get('slug', '?')} misses {', '.join(missing)} (v2 AD28)")
            continue
        if not PAGE_PATH.match(f"/{box.slug}/") or box.slug in slugs:
            problems.append(f"forms.json: ProefBox slug {box.slug!r} is not a unique lowercase slug")
        slugs.add(box.slug)
        for k in ("price_excl_vat", "grams", "varieties"):
            if not isinstance(box[k], (int, float)) or isinstance(box[k], bool) or box[k] <= 0:
                problems.append(f"forms.json: ProefBox {box.slug} {k} must be a positive number")
        if isinstance(box.varieties, int) and box.varieties > offered:
            problems.append(f"forms.json: ProefBox {box.slug} holds {box.varieties} varieties, only {offered} on offer (v2 R13)")
    if not slugs:
        problems.append("forms.json: the ProefBox needs at least one box (v2 R13)")
    return problems


def validate_rounds(rule):
    """v2 R11, AD23: site.json order_rounds: {"type": "semi_monthly", "close_days": [15, 30], "close_time": "23:59",
    "timezone": "Europe/Brussels"}. Close days 1 to 31 (past the end of a month they fall on its last day)."""
    if rule is None:
        return ["site.json: missing order_rounds (v2 R11, AD23)"]
    problems = []
    if rule.get("type") != "semi_monthly":
        problems.append("site.json: order_rounds type must be 'semi_monthly' (v2 AD23)")
    days = rule.get("close_days")
    if (not isinstance(days, list) or not days or len(set(days)) != len(days)
            or any(not isinstance(d, int) or isinstance(d, bool) or not 1 <= d <= 31 for d in days)):
        problems.append("site.json: order_rounds close_days must list distinct days 1 to 31")
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", str(rule.get("close_time", ""))):
        problems.append("site.json: order_rounds close_time must be HH:MM")
    try:
        ZoneInfo(str(rule.get("timezone", "")))
    except (ValueError, KeyError, OSError):
        problems.append("site.json: order_rounds timezone must be an IANA zone such as Europe/Brussels")
    return problems


def validate_nav(nav):
    """R5, R6, R8 (v2 R1) on nav.json: item count, CTA label and path, URL shape, no ChefBox label. A nav path
    may carry a query and fragment (v2 S3: Bestel points at /contact/?reden=...#formulier); its path part is checked."""
    problems = []
    items = nav.get("main", [])
    if not 1 <= len(items) <= NAV_MAX_ITEMS:
        problems.append(f"nav.json: {len(items)} items; the primary navigation holds 1 to {NAV_MAX_ITEMS} (v2 R1)")
    cta = nav.get("cta") or {}
    if cta.get("label") != NAV_CTA_LABEL or cta.get("path") != "/proefbox/":
        problems.append(f"nav.json: the CTA must be {NAV_CTA_LABEL!r} to /proefbox/ (R5, R6)")
    links = list(items) + [cta]
    for item in items:
        links += item.get("children", [])
    for col in nav.get("footer", []):
        links += [col] + list(col.get("links", []))
    for link in links:
        if "from" in link:
            if link["from"] not in ("varieties", "towns", "points"):
                problems.append(f"nav.json: unknown list {link['from']!r} (varieties, towns or points)")
            continue
        label = link.get("label", link.get("title", ""))
        if CHEFBOX.search(label):
            problems.append(f"nav.json: {label!r}: ChefBox never labels a navigation link (R5)")
        if "path" in link and not PAGE_PATH.match(re.split(r"[?#]", link["path"], maxsplit=1)[0]):
            problems.append(f"nav.json: path {link['path']!r} breaks the URL scheme (R8, AD5)")
    return problems


def resolve_nav(nav, varieties, towns, points=()):
    """nav.json with every {"from": ...} expanded into links: varieties in range in nav order, towns in nav order,
    sales and pick-up points in points.json order (v2 S13: /verkooppunten/#<slug>)."""
    def expand(links):
        out = []
        for link in links:
            if link.get("from") == "varieties":
                out += [AttrDict(label=v.name, path=f"/zwammen/{v.slug}/") for v in varieties]
            elif link.get("from") == "towns":
                out += [AttrDict(label=t.name, path=f"/verkooppunten/{t.slug}/")
                        for t in sorted(towns, key=lambda t: t.nav_order)]
            elif link.get("from") == "points":
                out += [AttrDict(label=p.name, path=f"/verkooppunten/#{p.slug}") for p in points]
            else:
                out.append(link)
        return out

    items = [AttrDict({**item, "children": expand(item.get("children", []))}) for item in nav["main"]]
    footer = [AttrDict({**col, "links": expand(col.get("links", []))}) for col in nav.get("footer", [])]
    return AttrDict(label=nav.label, main=items, cta=nav.cta, footer=footer)  # "main", not "items" (dict.items)


def in_range(varieties):
    """The six v1 varieties still shown in the v1 range blocks (homepage ring, Zwammen grid, nav, audience pages,
    recipes), in navigation order; S10 and S11 move those blocks to the catalogue (v2 AD21)."""
    return sorted((v for v in varieties if v.get("in_range")), key=lambda v: v.nav_order)


def catalogue(varieties):
    """Every variety in catalogue order: tier (Classic, Select, Exclusive), then the order of varieties.json."""
    return sorted(varieties, key=lambda v: TIERS.index(v.tier))


def orderable(variety):
    """v2 R4: only beschikbaar and beperkt varieties show a price and can be picked."""
    return variety.status in ORDERABLE


def on_offer(varieties):
    """The varieties a visitor can pick for a ProefBox (v2 R13, AC10) and, from S9, the pre-order: status
    beschikbaar or beperkt (v2 R4), in catalogue order. The one place that decides it."""
    return [v for v in catalogue(varieties) if orderable(v)]


FEATURED_PER_TIER = 2  # v2 R24: two featured varieties per tier on the homepage


def featured_for_home(varieties):
    """v2 R24: per tier (catalogue order) up to two varieties for the homepage: the featured ones (featured: true,
    Anthony's choice) that are orderable; a featured variety that is not orderable gives its place to the next
    orderable variety of the same tier in catalogue order (wrapping round), never one already shown. A tier with
    fewer orderable varieties shows what it has. {'classic': [v, v], 'select': [...], 'exclusive': [...]}"""
    out = {}
    for tier in TIERS:
        row = [v for v in catalogue(varieties) if v.tier == tier]
        chosen = [v for v in row if v.get("featured") and orderable(v)][:FEATURED_PER_TIER]
        for v in [v for v in row if v.get("featured") and not orderable(v)]:
            if len(chosen) >= FEATURED_PER_TIER:
                break
            start = row.index(v)
            nxt = next((w for w in row[start + 1:] + row[:start]
                        if orderable(w) and w not in chosen and not w.get("featured")), None)
            if nxt is not None:
                chosen.append(nxt)
        out[tier] = chosen
    return out


def consumer_price(price_excl, vat_percent):
    """v2 R6, AD21: price incl. VAT, rounded to cents (half up): 21 at 6 % -> Decimal('22.26')."""
    total = Decimal(str(price_excl)) * (100 + Decimal(str(vat_percent))) / 100
    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def tier_ranges(varieties, vat_percent):
    """v2 R7, AC5: per tier the lowest and highest price per kilo of its varieties, excl. and incl. VAT, derived
    from varieties.json only. {'classic': {'min_excl': 21, 'max_excl': 25, 'min_incl': Decimal, 'max_incl': ...}}"""
    out = {}
    for tier in TIERS:
        prices = [v.price_kg_excl for v in varieties if v.tier == tier]
        if prices:
            lo, hi = min(prices), max(prices)
            out[tier] = AttrDict(min_excl=lo, max_excl=hi, min_incl=consumer_price(lo, vat_percent),
                                 max_incl=consumer_price(hi, vat_percent))
    return out


def price_helpers(site, varieties):
    """Template globals for prices (v2 R6, R7): price_incl(v) and price_excl(v) as '€ 22,26', tier_range(tier) as
    '€ 22,26 – € 26,50' (incl. VAT; excl=True for the excl. VAT range). Only templates call these; none types a price."""
    vat = site.catalogue.vat_percent
    ranges = tier_ranges(varieties, vat)

    def tier_range(tier, excl=False):
        r = ranges[tier]
        lo, hi = (r.min_excl, r.max_excl) if excl else (r.min_incl, r.max_incl)
        return euro(lo) if lo == hi else f"{euro(lo)} – {euro(hi)}"

    offer = tier_ranges([v for v in varieties if orderable(v)], vat)

    def offer_range(tier, excl=False):
        """v2 R7 with R4: the range over the tier's orderable varieties only, or None when the tier has none
        (a binnenkort variety shows no price, so a tier of binnenkort varieties shows none either; S10)."""
        if tier not in offer:
            return None
        r = offer[tier]
        lo, hi = (r.min_excl, r.max_excl) if excl else (r.min_incl, r.max_incl)
        return euro(lo) if lo == hi else f"{euro(lo)} – {euro(hi)}"

    return {"price_incl": lambda v: euro(consumer_price(v.price_kg_excl, vat)),
            "price_excl": lambda v: euro(v.price_kg_excl), "tier_range": tier_range, "offer_range": offer_range,
            "orderable": orderable}


def euro(amount):
    """'€ 15' or '€ 15,50' (Belgian notation)."""
    text = f"{Decimal(str(amount)):.2f}".replace(".", ",")
    return "€ " + (text[:-3] if text.endswith(",00") else text)


DAYS_NL = ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag")
MONTHS_NL = ("januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
             "november", "december")


def _month_closes(rule, year, month):
    """The close moments of one month as aware datetimes in the rule's zone, in order. A close day past the end of
    the month falls on its last day (February); two days that fall together count once."""
    zone = ZoneInfo(rule.timezone)
    last = ((datetime(year + month // 12, month % 12 + 1, 1)) - timedelta(days=1)).day
    hour, minute = (int(x) for x in rule.close_time.split(":"))
    days = sorted({min(d, last) for d in rule.close_days})
    return [datetime(year, month, d, hour, minute, tzinfo=zone) for d in days]


def next_closes(rule, now, count=3):
    """v2 R11, AD23: the next `count` round closes strictly after `now` (an aware datetime), as aware datetimes in
    the rule's zone (Europe/Brussels: wall-clock time, so a close keeps its 23:59 across the DST changes).
    The same computation runs in the browser in js/preorder.js; this one renders the no-JS text."""
    local = now.astimezone(ZoneInfo(rule.timezone))
    year, month, out = local.year, local.month, []
    while len(out) < count:
        out += [c for c in _month_closes(rule, year, month) if c > now][:count - len(out)]
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out


def close_label(moment, year=True):
    """'dinsdag 30 december 2026' (the no-JS text; js/preorder.js writes the same with Intl nl-BE)."""
    text = f"{DAYS_NL[moment.weekday()]} {moment.day} {MONTHS_NL[moment.month - 1]}"
    return f"{text} {moment.year}" if year else text


def ordinal_nl(n):
    """Dutch ordinal: 1ste, 8ste, 15de, 20ste, 30ste (ste after 1, 8 and from 20 on, else de)."""
    return f"{n}ste" if n in (1, 8) or n >= 20 else f"{n}de"


def round_rule_text(rule):
    """'Een bestelronde sluit telkens op de 15de en de 30ste van de maand om 23:59 (in februari op de laatste dag).'"""
    days = sorted(rule.close_days)
    names = " en de ".join([", de ".join(ordinal_nl(d) for d in days[:-1]), ordinal_nl(days[-1])] if len(days) > 1
                           else [ordinal_nl(days[0])])
    feb = " (in februari op de laatste dag)" if max(days) > 28 else ""
    return f"Een bestelronde sluit telkens op de {names} van de maand om {rule.close_time}{feb}."


def round_helpers(rule, now):
    """Template global order_rounds(): the next three closes as {iso (UTC, for js/preorder.js), label, short,
    time}, computed at build time for the no-JS text (AD23). The browser recomputes them from the rule."""
    def order_rounds(count=3):
        return [AttrDict(iso=c.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), label=close_label(c),
                         short=close_label(c, year=False), time=rule.close_time)
                for c in next_closes(rule, now, count)]
    return {"order_rounds": order_rounds, "round_rule": rule, "round_rule_text": round_rule_text(rule)}


def offer_by_tier(varieties):
    """v2 R9: the varieties on offer (on_offer) grouped per tier in catalogue order: [(tier, [v, ...]), ...] with
    every tier, also one with nothing on offer (the pre-order picker says so)."""
    offer = on_offer(varieties)
    return [(tier, [v for v in offer if v.tier == tier]) for tier in TIERS]


def proefbox_boxes(form, varieties):
    """v2 R13, AD28: the ProefBox boxes of forms.json, with their display strings built from the data (prices are
    typed only in forms.json): price ('€ 15'), price_line ('€ 15 excl. btw · richtprijs'), size ('400 g · 2
    soorten') and value (the mail line: 'Mini Discovery (400 g, 2 soorten), € 15 excl. btw · richtprijs')."""
    cfg = form.boxes
    out = []
    for box in cfg["items"]:
        price = euro(box.price_excl_vat)
        price_line = f"{price} {cfg.price_note}"
        sort = cfg.variety_one if box.varieties == 1 else cfg.variety_many
        size = f"{box.grams} g · {box.varieties} {sort}"
        out.append(AttrDict({**box, "price": price, "price_line": price_line, "size": size,
                             "value": f"{box.name} ({box.grams} g, {box.varieties} {sort}), {price_line}"}))
    return out


# ---------- helpers ----------
def normalize_base(base):
    base = "/" + base.strip("/") + "/" if base.strip("/") else "/"
    return base


def make_helpers(site, base, images, static=STATIC):
    base = normalize_base(base)
    origin = site.origin.rstrip("/")
    by_id = {img.id: img for img in images}

    def url(path):
        """Internal path -> path under the base (AD4). '/zwammen/' -> '/gromush-site/zwammen/'."""
        if not isinstance(path, str) or not path.startswith("/") or path.startswith("//"):
            raise ValueError(f"url() needs a root-relative path like '/zwammen/', got {path!r}")
        return base[:-1] + path

    def abs_url(path):
        """Absolute URL for canonical, Open Graph and sitemap."""
        return origin + url(path)

    def t(key):
        """Shared interface string from site.json 'strings'."""
        if key not in site.strings:
            raise KeyError(f"no string {key!r} in site.json strings")
        return site.strings[key]

    def picture(image_id, cls="", sizes=None, loading=None, decorative=False):
        """<picture> with avif/webp sources and a jpeg/png fallback for an images.json entry (S3, R37)."""
        img = by_id.get(image_id)
        if img is None:
            raise KeyError(f"no image {image_id!r} in images.json")
        return render_picture(img, url=url, static_dir=static, cls=cls, sizes=sizes, loading=loading,
                              decorative=decorative)

    def mailto(subject):
        """Native form action of AD7 (no-JS path): 'mailto:<form_recipient>?subject=<percent-encoded>' (RFC 6068)."""
        return f"mailto:{site.form_recipient}?subject={quote(subject, safe='')}"

    return {"url": url, "abs_url": abs_url, "t": t, "picture": picture, "mailto": mailto}


# ---------- routes ----------
def routes(templates=TEMPLATES):
    """(template name, output file relative to out, page path) for every page template.
    pages/index.html -> /, pages/x/index.html and pages/x.html -> /x/, pages/404.html -> 404.html."""
    out = []
    for path in sorted((Path(templates) / "pages").rglob("*.html")):
        rel = path.relative_to(Path(templates) / "pages").as_posix()
        if rel == "404.html":
            out.append((f"pages/{rel}", "404.html", "/404.html"))
            continue
        stem = rel[: -len("index.html")] if rel.endswith("index.html") else rel[: -len(".html")] + "/"
        page_path = "/" + stem
        checked = "/" + page_path[len(DEV_PREFIX):] if page_path.startswith(DEV_PREFIX) else page_path
        if not PAGE_PATH.match(checked):
            raise BuildError(f"page path {page_path!r} breaks the URL scheme (R8, AD5)")
        out.append((f"pages/{rel}", page_path.lstrip("/") + "index.html", page_path))
    return out


# ---------- build ----------
def check_out_dir(out):
    if out.exists() and any(out.iterdir()) and not (out / ".nojekyll").exists():
        raise BuildError(f"{out} exists, is not empty and has no .nojekyll: not a build output, refusing to write")


def seo_helpers(data, abs_url, static):
    """S8 template globals: og_image('id') for a page's own og:image, jsonld_site/product/recipe (AD18)."""
    by_id = {img.id: img for img in data.images.images}

    def image(image_id):
        if image_id not in by_id:
            raise KeyError(f"no image {image_id!r} in images.json")
        return by_id[image_id]

    def image_url(image_id):
        return abs_url(seo.fallback_image(image(image_id), Path(static))[2])

    return {"og_image": lambda image_id: seo.og_image_tags(image(image_id), abs_url, Path(static)),
            **seo.make_jsonld(data.site, data.flags, data.towns.towns, abs_url, image_url)}


PRODUCT_TEMPLATE = "products/zwam.html"  # v2 S8: one template, rendered per variety; not under pages/, so not routed


def product_pages(env, varieties, copy, targets):
    """v2 S8, R4: /zwammen/<slug>/ from products/zwam.html for every variety in varieties.json, orderable or not,
    with its copy from src/data/copy/<slug>.json. A page template at the same path is an error."""
    out = []
    for v in catalogue(varieties):
        path = f"/zwammen/{v.slug}/"
        target = path.lstrip("/") + "index.html"
        if target in targets:
            raise BuildError(f"{path}: rendered by {PRODUCT_TEMPLATE} and by a page template")
        cat = env.globals["site"].catalogue
        status_label = cat.statuses[v.status] + (f" · {v.status_note}" if v.get("status_note") else "")
        html = env.get(PRODUCT_TEMPLATE).render(
            {"page": AttrDict(path=path, template=PRODUCT_TEMPLATE, dev=False), "variety": v, "copy": copy[v.slug],
             "ok": orderable(v), "cat": cat, "tier_name": cat.tiers[v.tier], "status_label": status_label})
        out.append((f"{PRODUCT_TEMPLATE} ({v.slug})", target, path, html))
    return out


# Long Dutch compounds in the copy that do not fit a 320 px column at 200 % text (R19, tools/textfit.js): a soft
# hyphen at the compound joint, so the browser can break them with a visible hyphen.
SOFT_HYPHENS = {"seizoensbeschikbaarheid": "seizoens\u00adbeschikbaarheid",
                "weersomstandigheden": "weers\u00adomstandigheden"}


def rich(text):
    """Copy markup (src/data/copy): the text escaped, then **bold** to <strong> and *italic* to <em lang="la">
    (italic is only used for Latin names)."""
    html = escape(text)
    for word, broken in SOFT_HYPHENS.items():
        html = html.replace(word, broken)
    html = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html)
    html = re.sub(r"\*(.+?)\*", r'<em lang="la">\1</em>', html)
    return Markup(html)


def plain_text(text):
    """Copy markup without the markup (meta descriptions, JSON-LD)."""
    return re.sub(r"\*+", "", text)


def hand_typed_ranges(templates=TEMPLATES):
    """v2 R7, AC5: (template, line, text) for every price range typed into a template."""
    hits = []
    for path in sorted(Path(templates).rglob("*.html")):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for m in HAND_RANGE.finditer(re.sub(r"{#.*?#}", "", line)):
                hits.append((path.relative_to(templates).as_posix(), n, m.group(0)))
    return hits


TOWN_TEMPLATE = "towns/gemeente.html"  # S19: one template (template H), rendered per delivery town; not under pages/
TOWN_COPY = ("title", "description", "image", "subtitle", "tagline", "intro", "region", "audiences", "route", "delivery",
             "proefbox")  # towns.json "page": the fields every town page needs


def town_pages(env, towns, targets):
    """S19, R28: /verkooppunten/<slug>/ from towns/gemeente.html for every delivery town in towns.json.
    A page template at the same path is an error."""
    out = []
    for t in sorted(towns, key=lambda t: t.nav_order):
        path = f"/verkooppunten/{t.slug}/"
        target = path.lstrip("/") + "index.html"
        if target in targets:
            raise BuildError(f"{path}: rendered by {TOWN_TEMPLATE} and by a page template")
        missing = [k for k in TOWN_COPY if k not in t.get("page", {})]
        if missing:
            raise BuildError(f"towns.json: {t.slug} page misses {', '.join(missing)} (S19)")
        html = env.get(TOWN_TEMPLATE).render(
            {"page": AttrDict(path=path, template=TOWN_TEMPLATE, dev=False), "town": t})
        out.append((f"{TOWN_TEMPLATE} ({t.slug})", target, path, html))
    return out


def forward_pages(env, redirects, targets):
    """Forward pages (layouts/forward.html: noindex, meta refresh 0 and a canonical to the target, one visible link)
    for every moved v1 URL in redirects.json (v2 R2, AD25), the fallback next to its 301 in _redirects. Moved
    product URLs (varieties.json former_slugs) get only the 301 (v2 S8). A page template at a forward path, or a
    target no page renders, is an error."""
    items = [(r["from"], r.to, r["from"],
               AttrDict(title=f"{r.label}: deze pagina is verhuisd",
                        description=f"Deze pagina heeft een nieuw adres: {r.label} op de site van GroMush. "
                                    "Je wordt meteen doorgestuurd.",
                        heading=r.label, text="Deze pagina is verhuisd naar een nieuw adres.",
                        link=f"Ga naar {r.label}"))
              for r in redirects]
    out = []
    for path, to, name, fw in items:
        target = path.lstrip("/") + "index.html"
        if not PAGE_PATH.match(path) or not PAGE_PATH.match(to):
            raise BuildError(f"forward {path} -> {to}: breaks the URL scheme (R8, AD5)")
        if target in targets:
            raise BuildError(f"{path}: a forward page (out of the range or moved, redirects.json) but a page template renders it")
        if to.lstrip("/") + "index.html" not in targets:
            raise BuildError(f"{path}: forward target {to} is not a page this build renders")
        html = env.get("layouts/forward.html").render(
            {"page": AttrDict(path=path, template="layouts/forward.html", dev=False), "forward": AttrDict(fw, to=to)})
        out.append((f"layouts/forward.html ({name})", target, path, html))
    return out


def host_rules(all_varieties, redirects, base):
    """Cloudflare Pages host files (gromush.be spec R1, R3; v2 R2). `_redirects`: a 301 for every moved v1 URL
    (redirects.json, which also get a forward page as the fallback on hosts without `_redirects`) and for every
    former product URL (varieties.json former_slugs, v2 S8: 301 only), with and without the trailing slash. `_headers`: noindex on the *.pages.dev copies
    (only gromush.be is indexed), long caching for fonts, one day for images, and two safe defaults.
    Docs: https://developers.cloudflare.com/pages/configuration/redirects/,
    https://developers.cloudflare.com/pages/configuration/headers/"""
    pairs = [(f"/zwammen/{old}/", f"/zwammen/{v.slug}/") for v in all_varieties for old in v.get("former_slugs", [])]
    pairs += [(r["from"], r.to) for r in redirects]
    prefix = base.rstrip("/")
    lines = []
    for frm, to in pairs:
        lines.append(f"{prefix}{frm.rstrip('/')} {prefix}{to} 301")
        lines.append(f"{prefix}{frm} {prefix}{to} 301")
    redirects_txt = "\n".join(lines) + "\n"
    headers_txt = (
        "https://:project.pages.dev/*\n  X-Robots-Tag: noindex\n"
        "https://:version.:project.pages.dev/*\n  X-Robots-Tag: noindex\n"
        f"{prefix}/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n"
        f"{prefix}/img/*\n  Cache-Control: public, max-age=86400\n"
        "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
    )
    return {"_redirects": redirects_txt, "_headers": headers_txt, ".assetsignore": ".nojekyll\n"}


def wip_pages(env, wip, targets):
    """'In opbouw' placeholders (src/data/wip.json) for sitemap pages no template renders yet: noindex, no canonical."""
    out = []
    for item in wip.pages:
        target = item.path.lstrip("/") + "index.html"
        if target in targets:
            continue
        html = env.get("layouts/wip.html").render(
            {"page": AttrDict(path=item.path, template="layouts/wip.html", dev=False), "wip": item})
        out.append((f"layouts/wip.html ({item.path})", target, item.path, html))
    return out


def write_pages(rendered, out, site, abs_url, og_default):
    """R1 and R40 checks on every rendered page, Open Graph on indexable ones, then write the pages,
    sitemap.xml and robots.txt (S8). Nothing is written when a check fails."""
    checked, problems = [], []
    for name, target, page_path, html in rendered:
        hits = brand_hits(html)
        if hits:
            raise BuildError(f"{name}: brand written as {hits[0]!r} (R1)")
        meta = seo.page_meta(html)
        checked.append((name, page_path, meta))
    problems += seo.check_pages(checked)
    if problems:
        raise BuildError("page metadata problems:\n  " + "\n  ".join(problems))
    written, sitemap = [], []
    for (name, target, page_path, html), (_, _, meta) in zip(rendered, checked):
        if seo.is_indexable(page_path, meta):
            if meta["canonical"] != abs_url(page_path):
                raise BuildError(f"{name}: canonical {meta['canonical']} is not {abs_url(page_path)} (R40)")
            html = seo.add_open_graph(html, meta, site, og_default)
            sitemap.append(abs_url(page_path))
        dest = out / target
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(html, encoding="utf-8")
        written.append(dest)
    for rel, text in (("sitemap.xml", seo.sitemap_xml(sorted(sitemap))), ("robots.txt", seo.robots_txt(abs_url("/sitemap.xml")))):
        (out / rel).write_text(text, encoding="utf-8")
        written.append(out / rel)
    return written


def home_helpers(varieties, towns_data):
    """S9 template globals for the homepage (plan AD13, S9): the radial opening's baked hyphae network and medallion
    places (src/gen/hyphae.py), and the delivery map with the van (src/gen/levering.py). Computed only when a template
    calls them; a town off the drawn route fails the build."""
    names = {v.key: v.name for v in varieties}
    by_key = {v.key: v for v in varieties}

    def hyphae_ring():
        return Markup(hyphae.ring_svg(frozenset(names)))

    def hyphae_medallions():
        return [AttrDict(m, variety=by_key[m["key"]]) for m in hyphae.medallions(names)]

    def levering_points():
        origin = towns_data.map.origin
        return [(origin.name, origin.x, origin.y, True)] + [(t.name, t.map.x, t.map.y, False) for t in towns_data.towns]

    def levering_map():
        points = levering_points()
        off = levering.route_check([(n, x, y) for n, x, y, _ in points])
        if off:
            raise BuildError(f"towns.json: {', '.join(off)} not on the drawn delivery route (src/gen/levering.py ROUTE)")
        return Markup(levering.map_svg(tuple((x, y, home) for _, x, y, home in points)))

    return {"hyphae_ring": hyphae_ring, "hyphae_medallions": hyphae_medallions, "levering_map": levering_map,
            "levering_van": lambda: Markup(levering.van_svg("lv1")), "levering_pos": levering.pct,
            "levering_van_style": levering.van_style, "levering_start": levering.V1_START,
            "levering_route_order": lambda towns: sorted(towns, key=lambda t: levering.route_pos(t.map.x, t.map.y))}


def build(base=None, out=ROOT / "docs", data_dir=DATA, templates=TEMPLATES, static=STATIC, now=None):
    out = Path(out)
    now = now or datetime.now(timezone.utc)
    data = load_data(data_dir)
    base = normalize_base(base if base is not None else data.site.base)
    check_out_dir(out)
    ranges = hand_typed_ranges(templates)
    if ranges:
        raise BuildError("price range typed in a template (v2 R7: use tier_range()):\n  "
                         + "\n  ".join(f"{t}:{n}: {text}" for t, n, text in ranges))
    helpers = make_helpers(data.site, base, data.images.images, static)
    varieties = in_range(data.varieties)
    page_routes = routes(templates)
    built_paths = {p for _, _, p in page_routes}
    env = Environment(templates, {
        **helpers, "site": data.site, "flags": data.flags, "data": data,
        "varieties": varieties, "base": base, "nav": resolve_nav(data.nav, varieties, data.towns.towns, data.points.points),
        **seo_helpers(data, helpers["abs_url"], static),
        **home_helpers(varieties, data.towns),
        "offer_varieties": on_offer(data.varieties),
        "catalogue": catalogue(data.varieties), "rich": rich, "plain_text": plain_text,
        **price_helpers(data.site, data.varieties),
        "proefbox_boxes": proefbox_boxes(data.forms.forms.proefbox, data.varieties),
        **round_helpers(data.site.order_rounds, now),
        "offer_by_tier": offer_by_tier(data.varieties),
        "featured_home": featured_for_home(data.varieties),  # v2 R24, S10: the homepage's six (or fewer)
        # v2 R1, R22: a link to a page a later slice builds (Horeca, S12) is only rendered once that page exists
        "has_page": lambda path: path in built_paths,
        "nutrition": nutrition_helper(data.nutrition),  # v2 R16 (S14): every nutrition table, from nutrition.json
    })
    rendered = []
    for name, target, page_path in page_routes:
        html = env.get(name).render({"page": AttrDict(path=page_path, template=name, dev=page_path.startswith(DEV_PREFIX))})
        rendered.append((name, target, page_path, html))
    if (Path(templates) / PRODUCT_TEMPLATE).is_file():
        rendered += product_pages(env, data.varieties, data.product_copy, {target for _, target, _, _ in rendered})
    if (Path(templates) / TOWN_TEMPLATE).is_file():
        rendered += town_pages(env, data.towns.towns, {target for _, target, _, _ in rendered})
    rendered += forward_pages(env, data.redirects.redirects, {target for _, target, _, _ in rendered})
    rendered += wip_pages(env, data.wip, {target for _, target, _, _ in rendered})
    written = write_pages(rendered, out, data.site, helpers["abs_url"], env.globals["og_image"](data.site.seo.og_image))
    for src in sorted(p for p in Path(static).rglob("*") if p.is_file() and p.name != ".DS_Store"):
        dest = out / src.relative_to(static)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        written.append(dest)
    (out / ".nojekyll").write_text("", encoding="utf-8")
    written.append(out / ".nojekyll")
    for rel, text in host_rules(data.varieties, data.redirects.redirects, base).items():
        (out / rel).write_text(text, encoding="utf-8")
        written.append(out / rel)
    stale = sorted(p for p in out.rglob("*") if p.is_file() and p not in set(written) and p.name != ".DS_Store")
    return written, stale, base


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the GroMush site into docs/.")
    parser.add_argument("--base", help="URL base path, e.g. /gromush-site/ (GitHub Pages) or / (domain root)")
    parser.add_argument("--out", default=str(ROOT / "docs"), help="output directory (default: docs)")
    args = parser.parse_args(argv)
    try:
        written, stale, base = build(base=args.base, out=Path(args.out))
    except (BuildError, TemplateError, KeyError, ValueError) as exc:
        print(f"build failed: {exc}", file=sys.stderr)
        return 1
    pages = sum(1 for p in written if p.suffix == ".html")
    print(f"{pages} pages written to {args.out} (base {base})")
    for p in stale:
        print(f"warning: stale file not produced by this build: {p}", file=sys.stderr)
    return 0
