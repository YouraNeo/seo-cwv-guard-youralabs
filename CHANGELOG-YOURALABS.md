# Changelog — YouraLabs Edition

All notable changes in the **YouraLabs Edition** of `seo-cwv-guard` (upstream MIT attribution preserved for **Bhanu Namikaze** and **agricidaniel**).

## v2.0.0 — YouraLabs Surgical Polish Release

### Added
- **`scripts/seo_quick_audit.py`**: Zero-dependency offline HTML SEO & CWV quick auditor built strictly on Python 3.10+ stdlib (`html.parser`, `json`, `re`, `pathlib`, `argparse`). Audits single HTML files or directories and outputs deterministic `0–100` scores, Grade (`A`–`F`), 7-category Score Breakdown Table, and `P0`/`P1`/`P2` Priority Fix Matrix in Markdown (`--format md`) or JSON (`--format json`).
- **Playwright SSRF Guard**: Added `assert_safe_url()` validation from `scripts/lib/safe_http.py` before `page.goto()` in:
  - `scripts/capture_screenshot.py`
  - `scripts/mobile_render_checker.py`
  - `scripts/javascript_render_audit.py`
  - `scripts/visual_regression_snapshot.py`

### Fixed
- **`scripts/seo_common.py` (`load_html`)**: Check `Path(source).is_file()` before any URL heuristic so relative filenames (`page.html`) and Windows backslash paths (`C:\site\page.html`, `.\page.html`) open cleanly as local files instead of being routed to `fetch_url()`.
- **`scripts/mobile_render_checker.py` (`_static_checks`)**: Fixed viewport lookup from `parsed.get("meta", {}).get("viewport", "")` to top-level `parsed.get("viewport") or ""`, eliminating false-positive critical viewport errors on every page.

### Changed
- **`SKILL.md` Slimming & Upgrade**: Reduced size from `19,845` bytes to `<8 KB` with portable YAML frontmatter (`name: seo-cwv-guard`, `version: 2.0.0`, `maintainer: YouraLabs`), negative triggers, harness-agnostic fetch guidance, cross-OS `python` / temp-dir conventions, Step 0 quick audit workflow, aligned 7-category scoring weights, and structured Executive SEO Verdict + Score Breakdown + `P0`/`P1`/`P2` output contract.
- **Safe Install Docs & Python 3.10+ Consistency**: Replaced remote pipe-to-shell install commands in `README.md` and `wiki/Installation.md` with clone-and-review + local `install.sh` / `install.ps1` instructions, and aligned Python requirements across docs and `install.ps1` to `Python 3.10+`.
- **Clean Release Packaging**: Built `dist/seo-cwv-guard-youralabs.zip` containing only runtime and documentation allowlist files (`SKILL.md`, `LICENSE`, `README.md`, `CHANGELOG-YOURALABS.md`, `pyproject.toml`, `requirements.txt`, `install.ps1`, `install.sh`, `scripts/`, `resources/`).
