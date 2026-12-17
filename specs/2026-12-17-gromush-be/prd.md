---
id: SPEC-2026-12-17-gromush-be
title: GroMush site live on gromush.be
status: in-progress      # draft | approved | in-progress | done | superseded
owner: Michael Thomas (Bleu Chaud)
approved_by:
approved_on:
linear:
supersedes:
---

# GroMush site live on gromush.be

## Problem and outcome

The site runs at https://michtio.github.io/gromush-site/. gromush.be shows a TransIP parking page ("Bezet!"). The domain now uses Cloudflare's nameservers, in Anthony's Cloudflare account (`margo` and `meg.ns.cloudflare.com`, at the .be registry since 17 Dec 2026), and Anthony's email runs on Google Workspace. Outcome: the same static site answers at https://gromush.be, the old GitHub link forwards there, and email keeps working.

## Requirements

- **R1** https://gromush.be/ MUST serve the site from GitHub Pages (`main:/docs`), built with base `/` and origin `https://gromush.be`, so canonical, Open Graph and sitemap URLs use gromush.be. (MUST)
- **R2** `www.gromush.be` MUST redirect to `gromush.be`, and `http://` to `https://` ("Enforce HTTPS" on). (MUST)
- **R3** https://michtio.github.io/gromush-site/ and its paths MUST forward to the same paths on gromush.be. GitHub Pages does this itself once the custom domain is set. (MUST)
- **R4** Email MUST keep working: the Cloudflare zone carries the Google Workspace MX, SPF, DKIM (`google._domainkey`) and site-verification records exactly as they were at TransIP. (MUST)
- **R5** The build MUST write `docs/CNAME` (`gromush.be`) itself, so a rebuild never removes it. (MUST)
- **R6** The GitHub records MUST be "DNS only" in Cloudflare (not proxied), so GitHub can issue and renew the HTTPS certificate. No new running cost: Cloudflare Free, GitHub Pages free. (MUST)
- **R7** The custom domain SHOULD be verified for the GitHub account (TXT `_github-pages-challenge-michtio.gromush.be`) against takeover. (SHOULD)

## Acceptance criteria

- **AC1 (R1)** Given `curl -sI https://gromush.be/`, then 200, and the page's canonical is `https://gromush.be/`. `https://gromush.be/sitemap.xml` lists only `https://gromush.be/...` URLs.
- **AC2 (R2)** Given `http://gromush.be/` and `https://www.gromush.be/`, then each ends at `https://gromush.be/` with a 301.
- **AC3 (R3)** Given `https://michtio.github.io/gromush-site/zwammen/`, then it ends at `https://gromush.be/zwammen/`.
- **AC4 (R4)** Given `dig MX`, `TXT` and `TXT google._domainkey` for gromush.be through the Cloudflare nameservers, then they equal the TransIP values recorded below.
- **AC5 (R5)** Given `python3 -I build.py`, then `docs/CNAME` contains `gromush.be` and the build reports no stale files.
- **AC6 (R1, R6)** Given the standard gate (`tools/qa.sh --all` with base `/`), then all steps pass.

## Records (from TransIP, 17 Dec 2026)

MX `1 SMTP.GOOGLE.com`; TXT `v=spf1 include:_spf.google.com ~all`; TXT `google-site-verification=TbLTM8Eif83cPP9itzG3shQIahwpk1jNgV3GnTLoWiI`; TXT `google._domainkey` (DKIM key, full value in the 17 Dec conversation and at TransIP). No DMARC record existed.

## Non-goals

No redirects from the old domain content (it was a parking page). No Cloudflare proxy, caching rules or Workers. No email changes.

## Open questions

None.

## Decisions log

| Date | Decision | Ruled by |
|---|---|---|
| 2026-12-17 | Launch on gromush.be now, after the ProefBox rebuild (S17 of the v2 spec). | Michael ("And then it needs to go online on gromush.be") |
| 2026-12-17 | Apex `gromush.be` is the primary domain (matches the site's copy and email); `www` redirects to it. GitHub records DNS only. | Claude |
