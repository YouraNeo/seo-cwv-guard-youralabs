---
name: seo-cwv-guard
version: 2.0.0
maintainer: YouraLabs
description: >
  Evidence-first SEO, Core Web Vitals (INP/LCP/CLS), schema, and GitHub repo
  auditor with an offline zero-dependency quick check (`seo_quick_audit.py`)
  and 90 deterministic verification scripts. Use for site/page/article SEO
  audits, technical/schema/CWV checks, GEO/AEO, hreflang, or GitHub repo SEO.
  Do NOT use for paid ad campaigns (PPC/Google Ads), social media scheduling,
  or generic copywriting unrelated to search/CWV.
---

# SEO & CWV Guard

Evidence-first SEO skill with 16 specialized sub-skills, 10 specialist agents, and 90 scripts (`89` Python + `1` shell) for website, article, and GitHub repository audits.

> `<SKILL_DIR>` = directory containing this `SKILL.md`. Use `python` across Windows/macOS/Linux and your OS temp directory (e.g. `$TEMP` / `$TMPDIR`) for scratch HTML files.

## Routing & Sub-Skills

| Command | Sub-Skill | Scope |
|---|---|---|
| `seo audit <target>` | [seo-audit](resources/skills/seo-audit.md) | Full site/HTML audit & score |
| `seo page <target>` | [seo-page](resources/skills/seo-page.md) | Single-page deep dive |
| `seo technical <target>` | [seo-technical](resources/skills/seo-technical.md) | Crawl, indexability, CWV, security |
| `seo content <target>` | [seo-content](resources/skills/seo-content.md) | Content quality & E-E-A-T |
| `seo schema <target>` | [seo-schema](resources/skills/seo-schema.md) | JSON-LD detection & validation |
| `seo sitemap <target>` | [seo-sitemap](resources/skills/seo-sitemap.md) | XML sitemap audit & generation |
| `seo images <target>` | [seo-images](resources/skills/seo-images.md) | Alt text, dimensions (CLS), formats |
| `seo geo <target>` | [seo-geo](resources/skills/seo-geo.md) | AI search readiness (GEO) |
| `seo aeo <target>` | [seo-aeo](resources/skills/seo-aeo.md) | Answer Engine / Featured Snippets |
| `seo links <target>` | [seo-links](resources/skills/seo-links.md) | Internal & external link health |
| `seo programmatic <target>` | [seo-programmatic](resources/skills/seo-programmatic.md) | Programmatic SEO quality gates |
| `seo competitors <target>` | [seo-competitor-pages](resources/skills/seo-competitor-pages.md) | Comparison & alternative pages |
| `seo hreflang <target>` | [seo-hreflang](resources/skills/seo-hreflang.md) | International SEO / hreflang |
| `seo article <target>` | [seo-article](resources/skills/seo-article.md) | Article extraction & optimization |
| `seo plan <target>` | [seo-plan](resources/skills/seo-plan.md) | Strategic SEO & industry templates |
| `seo github <owner/repo>` | [seo-github](resources/skills/seo-github.md) | GitHub repo SEO & traffic archival |

Generic requests (`run SEO audit on <url-or-file>`) map to a full single-page or local-directory audit.

## Execution Workflow

### Step 0 — Instant Zero-Dependency Offline Audit

When auditing local HTML files, build artifacts, or offline exports, run the stdlib-only quick auditor first (zero `pip install` needed):

```bash
python <SKILL_DIR>/scripts/seo_quick_audit.py <html-file-or-dir> --format md
python <SKILL_DIR>/scripts/seo_quick_audit.py <html-file-or-dir> --format json
```

### Step 1 — Collect Evidence (Live URLs & Deep Checks)

Use your environment's page-fetch tool or bundled scripts (`requests` + `beautifulsoup4` optional for live checks; never use third-party scrape mirrors as primary evidence):

```bash
python <SKILL_DIR>/scripts/fetch_page.py <url> --output <temp_dir>/page.html
python <SKILL_DIR>/scripts/parse_html.py <temp_dir>/page.html --url <url> --json
python <SKILL_DIR>/scripts/pagespeed.py <url> --strategy mobile --json
python <SKILL_DIR>/scripts/robots_checker.py <url> --json
python <SKILL_DIR>/scripts/llms_txt_checker.py <url> --json
python <SKILL_DIR>/scripts/security_headers.py <url> --json
python <SKILL_DIR>/scripts/broken_links.py <url> --workers 5 --json
python <SKILL_DIR>/scripts/mobile_render_checker.py <url-or-file> --json
python <SKILL_DIR>/scripts/validate_schema.py <temp_dir>/page.html
```

Optional visual/JS checks (requires Playwright) and HTML dashboard:
```bash
python <SKILL_DIR>/scripts/capture_screenshot.py <url> --all
python <SKILL_DIR>/scripts/javascript_render_audit.py <url> --json
python <SKILL_DIR>/scripts/generate_report.py <url> --output SEO-REPORT.html
```

For GitHub repositories, use `--provider auto` (`GITHUB_TOKEN`/`GH_TOKEN` or `gh` CLI):
```bash
python <SKILL_DIR>/scripts/github_seo_report.py --repo <owner/repo> --provider auto --markdown GITHUB-SEO-REPORT.md --action-plan GITHUB-ACTION-PLAN.md --json
```

### Step 2 — Specialist Agents, References & Verification

Load relevant specialists in `resources/agents/` (`seo-technical.md`, `seo-content.md`, `seo-performance.md`, `seo-schema.md`, `seo-sitemap.md`, `seo-visual.md`, `seo-verifier.md`) and standards in `resources/references/` (`llm-audit-rubric.md`, `cwv-thresholds.md`, `quality-gates.md`, `schema-types.md`, `eeat-framework.md`, `google-seo-reference.md`). Deduplicate findings before reporting:

```bash
python <SKILL_DIR>/scripts/finding_verifier.py --findings-json <raw_findings.json> --json
```

## Aligned 7-Category Scoring Model

| Category | Weight | Primary Signals |
|---|---|---|
| Technical & Meta | 25% | `<title>` (30–60 chars), meta description (120–160 chars), canonical, `<html lang>` |
| Mobile & CWV | 15% | `<meta name="viewport">` (`width=device-width`), INP/LCP/CLS, tap targets |
| Content & Headings | 20% | Single `<h1>`, sequential headings, readability, E-E-A-T depth |
| Schema / Structured Data | 15% | Valid JSON-LD (`@context`/`@type`), no deprecated/restricted types |
| Image Optimization | 10% | `alt` attributes, explicit `width`/`height` (CLS), modern formats |
| Social & Open Graph | 5% | `og:title`, `og:description`, `og:image`, `twitter:card` |
| Crawl & Links | 10% | `robots`/noindex checks, broken/placeholder links, internal links, sitemaps |

**Grade Scale**: `A` (90–100), `B` (80–89), `C` (70–79), `D` (60–69), `F` (0–59).

## Output Contract

Always structure audit responses with:
1. **Executive SEO Verdict**: Overall `0–100` score, Grade (`A`–`F`), scope, and `P0` / `P1` / `P2` counts.
2. **Score Breakdown Table**: All 7 categories with weight, score, and Pass/Warn/Fail status.
3. **Priority Fix Matrix (`P0` / `P1` / `P2`)**:
   - **P0 (Critical)**: Blocks indexing, missing title/desc/viewport/H1, broken JSON-LD.
   - **P1 (High)**: Length/canonical/lang gaps, heading skips, missing image `alt` or `width`/`height`, noindex warning, placeholder links.
   - **P2 (Medium)**: Incomplete Open Graph / Twitter Card, empty anchor text.
   - Every finding cites `Finding`, `Evidence`, `Confidence` (`Confirmed`/`Likely`/`Hypothesis`), and `Fix`.
4. **File Deliverables (full/page audits)**: Write `FULL-AUDIT-REPORT.md` and `ACTION-PLAN.md` in the working directory (plus `SEO-REPORT.html` if generated). If network/API checks fail, mark as environment limitations and continue with offline/HTML evidence.

## Critical Guardrails

- **INP, never FID** (FID retired Sept 2024).
- **JSON-LD only** (never recommend Microdata/RDFa); **HowTo deprecated** (Sept 2023); **FAQPage restricted** to gov/healthcare (Aug 2023).
- **E-E-A-T applies to all competitive queries**; **100% mobile-first indexing**.
- **AI crawlers**: Audit `robots.txt` for `GPTBot`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`, `CCBot`.
- **Runtime**: Python 3.10+ (`requests`, `beautifulsoup4`, `lxml` optional for live/deep scripts; `playwright` optional for visual checks; `seo_quick_audit.py` needs zero packages).
