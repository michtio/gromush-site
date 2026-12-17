---
id: PLAN-2026-12-17-gromush-be
prd: SPEC-2026-12-17-gromush-be
status: in-progress      # draft | approved | in-progress | done
approved_by:
approved_on:
---

# Plan: gromush.be

Sources: GitHub Docs, "Managing a custom domain for your GitHub Pages site" and "Verifying your custom domain for GitHub Pages", and the REST reference for `PUT /repos/{owner}/{repo}/pages` (fields `cname`, `https_enforced`, `source`).

## S1: DNS in Cloudflare (Michael, in the dashboard)

The Cloudflare CLI login on this machine can read zones but not write DNS, so Michael does this step.

- **Delete** A `gromush.be` → `37.97.254.27` (TransIP parking).
- **Add**, all "DNS only" (grey cloud):
  - A `@` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
  - AAAA `@` → `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153`
  - CNAME `www` → `michtio.github.io`
  - TXT `google._domainkey` → the DKIM value (R4; still missing)
  - optional (R7): TXT `_github-pages-challenge-michtio` → the value GitHub shows at github.com/settings/pages, "Add a domain"
- **Keep** MX, SPF and google-site-verification.
- **Gate:** `dig @margo.ns.cloudflare.com` for A, AAAA, CNAME www, MX, TXT and DKIM shows the values above (AC4).

## S2: Build for the root domain (Claude)

- `site.json`: `origin` `https://gromush.be`, `base` `/`. `build.py` writes `docs/CNAME` from the origin's host when it is not a `github.io` host (R5). `tools/qa.sh` default base `/`. README "Deploy" section updated.
- **Gate:** unit tests green; AC5; `tools/qa.sh --all` passes with base `/` (AC6).

## S3: Switch GitHub Pages (Claude, after S1 and S2)

- Merge S2 to `main`. Set the custom domain: `gh api -X PUT repos/michtio/gromush-site/pages -f cname=gromush.be -f 'source[branch]=main' -f 'source[path]=/docs'`.
- When GitHub has issued the certificate (up to 24 hours), set `https_enforced=true`.
- **Gate:** AC1, AC2, AC3 by `curl`. Lighthouse mobile on `https://gromush.be/` with the v1 budgets.

Between the S2 merge and DNS resolving to GitHub, the github.io link forwards to a domain that may not answer yet. S1 goes first to keep that gap short.
