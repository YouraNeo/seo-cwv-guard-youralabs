#!/usr/bin/env python3
"""Zero-dependency offline HTML SEO & CWV quick auditor (Python stdlib only)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

CATEGORY_SPECS = [
    ("technical_meta", "Technical & Meta", 25),
    ("mobile_viewport", "Mobile & Viewport", 15),
    ("content_headings", "Content & Headings", 20),
    ("schema", "Schema / Structured Data", 15),
    ("images", "Image Optimization", 10),
    ("social_og", "Social & Open Graph", 5),
    ("crawl_links", "Crawl & Links", 10),
]

PLACEHOLDER_HREFS = {"", "#", "#todo", "about:blank"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


class _QuickHTMLParser(HTMLParser):
    """Stdlib HTML parser extracting SEO, schema, image, heading, and link signals."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str | None = None
        self.titles: list[str] = []
        self.meta: dict[str, str] = {}
        self.canonicals: list[str] = []
        self.headings: list[tuple[int, str]] = []
        self.images: list[dict] = []
        self.links: list[dict] = []
        self.json_ld_raw: list[str] = []

        self._in_title = False
        self._title_buf: list[str] = []
        self._heading_level: int | None = None
        self._heading_buf: list[str] = []
        self._in_json_ld = False
        self._json_ld_buf: list[str] = []
        self._in_link = False
        self._link_attrs: dict[str, str | None] = {}
        self._link_buf: list[str] = []
        self._link_has_accessible_img = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attr_map = {k.lower(): v for k, v in attrs}

        if tag == "html" and self.html_lang is None:
            lang = attr_map.get("lang")
            self.html_lang = lang.strip() if lang is not None else None
        elif tag == "title":
            self._in_title = True
            self._title_buf = []
        elif tag == "meta":
            key = (attr_map.get("name") or attr_map.get("property") or "").strip().lower()
            if key and attr_map.get("content") is not None:
                self.meta[key] = attr_map["content"].strip()
        elif tag == "link":
            rel_tokens = {tok.strip().lower() for tok in (attr_map.get("rel") or "").split() if tok.strip()}
            if "canonical" in rel_tokens:
                href = (attr_map.get("href") or "").strip()
                if href:
                    self.canonicals.append(href)
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._heading_level = int(tag[1])
            self._heading_buf = []
        elif tag == "img":
            style = re.sub(r"\s+", "", (attr_map.get("style") or "").lower())
            is_fill = (
                attr_map.get("data-nimg") == "fill"
                or ("position:absolute" in style and "width:100%" in style and "height:100%" in style)
            )
            alt_val = attr_map.get("alt")
            self.images.append({
                "src": (attr_map.get("src") or attr_map.get("data-src") or "").strip(),
                "alt": alt_val,
                "width": attr_map.get("width"),
                "height": attr_map.get("height"),
                "is_responsive_fill": is_fill,
            })
            if self._in_link and alt_val and alt_val.strip():
                self._link_has_accessible_img = True
        elif tag == "a":
            self._in_link = True
            self._link_attrs = attr_map
            self._link_buf = []
            self._link_has_accessible_img = False
        elif tag == "script":
            stype = (attr_map.get("type") or "").strip().lower()
            if "ld+json" in stype:
                self._in_json_ld = True
                self._json_ld_buf = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title" and self._in_title:
            text = re.sub(r"\s+", " ", "".join(self._title_buf)).strip()
            self.titles.append(text)
            self._in_title = False
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"} and self._heading_level == int(tag[1]):
            text = re.sub(r"\s+", " ", "".join(self._heading_buf)).strip()
            self.headings.append((self._heading_level, text))
            self._heading_level = None
        elif tag == "a" and self._in_link:
            text = re.sub(r"\s+", " ", "".join(self._link_buf)).strip()
            self.links.append({
                "href": self._link_attrs.get("href"),
                "text": text,
                "aria_label": (self._link_attrs.get("aria-label") or self._link_attrs.get("title") or "").strip(),
                "has_img_alt": self._link_has_accessible_img,
            })
            self._in_link = False
        elif tag == "script" and self._in_json_ld:
            self.json_ld_raw.append("".join(self._json_ld_buf).strip())
            self._in_json_ld = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_buf.append(data)
        if self._heading_level is not None:
            self._heading_buf.append(data)
        if self._in_link:
            self._link_buf.append(data)
        if self._in_json_ld:
            self._json_ld_buf.append(data)


def _grade_for_score(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def _add_issue(
    issues: list[dict],
    penalties: dict[str, int],
    *,
    priority: str,
    category: str,
    penalty: int,
    file_label: str,
    issue: str,
    evidence: str,
    fix: str,
) -> None:
    penalties[category] = min(100, penalties[category] + penalty)
    issues.append({
        "priority": priority,
        "category": category,
        "file": file_label,
        "issue": issue,
        "evidence": evidence,
        "fix": fix,
    })


def _validate_json_ld_blocks(raw_blocks: list[str]) -> tuple[int, int, list[str]]:
    valid_count = 0
    invalid_count = 0
    errors: list[str] = []

    for idx, raw in enumerate(raw_blocks, start=1):
        if not raw:
            invalid_count += 1
            errors.append(f"Block #{idx}: empty JSON-LD script tag")
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            invalid_count += 1
            errors.append(f"Block #{idx}: invalid JSON ({exc.msg})")
            continue

        nodes = payload if isinstance(payload, list) else [payload]
        if not nodes or not all(isinstance(node, dict) for node in nodes):
            invalid_count += 1
            errors.append(f"Block #{idx}: expected JSON object or array of objects")
            continue

        has_type_and_ctx = any(
            ("@context" in node or "@graph" in node) and ("@type" in node or "@graph" in node)
            for node in nodes
        )
        if not has_type_and_ctx:
            invalid_count += 1
            errors.append(f"Block #{idx}: missing @context or @type")
            continue
        valid_count += 1

    return valid_count, invalid_count, errors


def audit_html(html: str, file_label: str) -> dict:
    """Audit a single HTML string and return deterministic scores, grade, and findings."""
    parser = _QuickHTMLParser()
    parser.feed(html or "")
    parser.close()

    penalties = {key: 0 for key, _, _ in CATEGORY_SPECS}
    issues: list[dict] = []

    # 1. Technical & Meta
    title = parser.titles[0] if parser.titles else ""
    if not title:
        _add_issue(
            issues, penalties, priority="P0", category="technical_meta", penalty=40,
            file_label=file_label, issue="Missing or empty <title> tag",
            evidence="No non-empty <title> found",
            fix="Add a unique <title> between 30 and 60 characters.",
        )
    elif len(title) < 30 or len(title) > 60:
        _add_issue(
            issues, penalties, priority="P1", category="technical_meta", penalty=15,
            file_label=file_label, issue="Title length outside 30-60 character target",
            evidence=f"Title length is {len(title)} chars ({title[:50]!r})",
            fix="Tune <title> to 30-60 characters to avoid truncation or thin signals.",
        )

    desc = parser.meta.get("description", "")
    if not desc:
        _add_issue(
            issues, penalties, priority="P0", category="technical_meta", penalty=35,
            file_label=file_label, issue="Missing or empty <meta name=\"description\">",
            evidence="No <meta name=\"description\"> content found",
            fix="Add a descriptive <meta name=\"description\"> between 120 and 160 characters.",
        )
    elif len(desc) < 120 or len(desc) > 160:
        _add_issue(
            issues, penalties, priority="P1", category="technical_meta", penalty=15,
            file_label=file_label, issue="Meta description length outside 120-160 character target",
            evidence=f"Description length is {len(desc)} chars",
            fix="Adjust meta description to 120-160 characters for optimal SERP snippets.",
        )

    if not parser.canonicals:
        _add_issue(
            issues, penalties, priority="P1", category="technical_meta", penalty=15,
            file_label=file_label, issue="Missing <link rel=\"canonical\">",
            evidence="No canonical link tag found",
            fix="Add <link rel=\"canonical\" href=\"https://...\"> pointing to the preferred URL.",
        )

    if not parser.html_lang:
        _add_issue(
            issues, penalties, priority="P1", category="technical_meta", penalty=10,
            file_label=file_label, issue="Missing <html lang> attribute",
            evidence="<html> element lacks a non-empty lang attribute",
            fix="Set a valid BCP-47 language tag such as <html lang=\"en\">.",
        )

    # 2. Mobile & Viewport
    viewport = parser.meta.get("viewport", "")
    if not viewport:
        _add_issue(
            issues, penalties, priority="P0", category="mobile_viewport", penalty=100,
            file_label=file_label, issue="Missing <meta name=\"viewport\">",
            evidence="No viewport meta tag detected",
            fix="Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">.",
        )
    elif "width=device-width" not in viewport.lower():
        _add_issue(
            issues, penalties, priority="P0", category="mobile_viewport", penalty=70,
            file_label=file_label, issue="Viewport meta lacks width=device-width",
            evidence=f"viewport={viewport!r}",
            fix="Include width=device-width, initial-scale=1 in the viewport meta tag.",
        )

    # 3. Content & Headings
    h1_count = sum(1 for lvl, _ in parser.headings if lvl == 1)
    if h1_count == 0:
        _add_issue(
            issues, penalties, priority="P0", category="content_headings", penalty=60,
            file_label=file_label, issue="Missing <h1> heading",
            evidence="0 <h1> elements found",
            fix="Add a single clear <h1> matching the page's primary topic.",
        )
    elif h1_count > 1:
        _add_issue(
            issues, penalties, priority="P1", category="content_headings", penalty=30,
            file_label=file_label, issue="Multiple <h1> headings found",
            evidence=f"{h1_count} <h1> elements detected",
            fix="Use exactly one primary <h1> and demote secondary headings to <h2>+.",
        )

    skips: list[str] = []
    prev_level = 0
    for level, _ in parser.headings:
        if prev_level and level > prev_level + 1:
            skips.append(f"h{prev_level}->h{level}")
        prev_level = level
    if skips:
        _add_issue(
            issues, penalties, priority="P1", category="content_headings", penalty=30,
            file_label=file_label, issue="Heading hierarchy skip detected",
            evidence=", ".join(skips[:5]),
            fix="Keep heading levels sequential (h1 -> h2 -> h3) without skipping levels.",
        )

    # 4. Schema / Structured Data
    valid_schema, invalid_schema, schema_errors = _validate_json_ld_blocks(parser.json_ld_raw)
    if invalid_schema:
        _add_issue(
            issues, penalties, priority="P0", category="schema", penalty=80,
            file_label=file_label, issue="Invalid JSON-LD structured data",
            evidence="; ".join(schema_errors[:3]),
            fix="Fix JSON syntax and ensure valid @context and @type properties.",
        )
    elif valid_schema == 0:
        _add_issue(
            issues, penalties, priority="P1", category="schema", penalty=100,
            file_label=file_label, issue="Missing JSON-LD structured data",
            evidence="No <script type=\"application/ld+json\"> found",
            fix="Add valid JSON-LD schema (e.g. WebPage, Article, Product, Organization).",
        )

    # 5. Image Optimization
    missing_alt = [img["src"] or "<img without src>" for img in parser.images if img["alt"] is None]
    missing_dims = [
        img["src"] or "<img without src>"
        for img in parser.images
        if not img["is_responsive_fill"] and (not img["width"] or not img["height"])
    ]
    if missing_alt:
        _add_issue(
            issues, penalties, priority="P1", category="images", penalty=50,
            file_label=file_label, issue=f"{len(missing_alt)} image(s) missing alt attribute",
            evidence=", ".join(missing_alt[:4]),
            fix="Add descriptive alt attributes to content images (or alt=\"\" if decorative).",
        )
    if missing_dims:
        _add_issue(
            issues, penalties, priority="P1", category="images", penalty=50,
            file_label=file_label, issue=f"{len(missing_dims)} image(s) missing width/height (CLS risk)",
            evidence=", ".join(missing_dims[:4]),
            fix="Set explicit width and height attributes on <img> tags to prevent layout shifts.",
        )

    # 6. Social & Open Graph
    missing_og = [tag for tag in ("og:title", "og:description", "og:image") if not parser.meta.get(tag)]
    if missing_og:
        _add_issue(
            issues, penalties, priority="P2", category="social_og", penalty=60,
            file_label=file_label, issue="Incomplete Open Graph metadata",
            evidence="Missing: " + ", ".join(missing_og),
            fix="Add og:title, og:description, and og:image meta tags for rich link previews.",
        )
    if not parser.meta.get("twitter:card"):
        _add_issue(
            issues, penalties, priority="P2", category="social_og", penalty=40,
            file_label=file_label, issue="Missing Twitter Card meta tag",
            evidence="Missing twitter:card",
            fix="Add <meta name=\"twitter:card\" content=\"summary_large_image\">.",
        )

    # 7. Crawl & Links
    robots_val = parser.meta.get("robots", "").lower()
    if "noindex" in robots_val or re.search(r"\bnone\b", robots_val):
        _add_issue(
            issues, penalties, priority="P1", category="crawl_links", penalty=60,
            file_label=file_label, issue="Meta robots contains noindex directive",
            evidence=f"robots={parser.meta.get('robots')!r}",
            fix="Verify noindex is intentional; remove it if this page should appear in search.",
        )

    placeholder_links = []
    empty_anchor_links = []
    for link in parser.links:
        href = link["href"]
        href_norm = (href or "").strip().lower()
        if href is None or href_norm in PLACEHOLDER_HREFS or href_norm.startswith("javascript:"):
            placeholder_links.append(href if href is not None else "<missing href>")
        elif not link["text"] and not link["aria_label"] and not link["has_img_alt"]:
            empty_anchor_links.append(href)

    if placeholder_links:
        _add_issue(
            issues, penalties, priority="P1", category="crawl_links", penalty=40,
            file_label=file_label, issue=f"{len(placeholder_links)} empty or placeholder link(s)",
            evidence=", ".join(placeholder_links[:4]),
            fix="Replace #, empty, or javascript: hrefs with crawlable URLs or <button> elements.",
        )
    if empty_anchor_links:
        _add_issue(
            issues, penalties, priority="P2", category="crawl_links", penalty=20,
            file_label=file_label, issue=f"{len(empty_anchor_links)} link(s) without anchor text or aria-label",
            evidence=", ".join(empty_anchor_links[:4]),
            fix="Provide descriptive anchor text or aria-label for every crawlable link.",
        )

    category_scores = {}
    weighted_sum = 0
    for key, label, weight in CATEGORY_SPECS:
        cat_score = max(0, 100 - penalties[key])
        category_scores[key] = {"label": label, "weight": weight, "score": cat_score}
        weighted_sum += cat_score * weight

    overall_score = round(weighted_sum / 100)
    priority_counts = {
        "P0": sum(1 for item in issues if item["priority"] == "P0"),
        "P1": sum(1 for item in issues if item["priority"] == "P1"),
        "P2": sum(1 for item in issues if item["priority"] == "P2"),
    }

    return {
        "file": file_label,
        "score": overall_score,
        "grade": _grade_for_score(overall_score),
        "priority_counts": priority_counts,
        "categories": category_scores,
        "signals": {
            "title_length": len(title),
            "description_length": len(desc),
            "has_canonical": bool(parser.canonicals),
            "has_viewport": bool(viewport),
            "lang": parser.html_lang,
            "h1_count": h1_count,
            "heading_skips": skips,
            "image_count": len(parser.images),
            "json_ld_valid": valid_schema,
            "json_ld_invalid": invalid_schema,
            "link_count": len(parser.links),
        },
        "issues": issues,
    }


def collect_html_files(target: Path) -> list[Path]:
    """Return HTML files from a single file path or recursive directory."""
    if target.is_file():
        return [target]
    files = []
    for path in sorted(target.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".html", ".htm"}:
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        files.append(path)
    return files


def audit_target(target_path: Path) -> dict:
    """Audit a file or directory and aggregate summary metrics."""
    files = collect_html_files(target_path)
    if not files:
        raise FileNotFoundError(f"No HTML files found at: {target_path}")

    base = target_path if target_path.is_dir() else target_path.parent
    results = []
    for path in files:
        label = path.name if target_path.is_file() else path.relative_to(base).as_posix()
        html = path.read_text(encoding="utf-8", errors="replace")
        results.append(audit_html(html, label))

    overall_score = round(sum(r["score"] for r in results) / len(results))
    agg_categories = {}
    for key, label, weight in CATEGORY_SPECS:
        avg = round(sum(r["categories"][key]["score"] for r in results) / len(results))
        agg_categories[key] = {"label": label, "weight": weight, "score": avg}

    all_issues = [item for r in results for item in r["issues"]]
    priority_order = {"P0": 0, "P1": 1, "P2": 2}
    all_issues.sort(key=lambda item: (priority_order[item["priority"]], item["file"], item["category"]))

    return {
        "target": str(target_path),
        "files_audited": len(results),
        "overall": {
            "score": overall_score,
            "grade": _grade_for_score(overall_score),
            "priority_counts": {
                "P0": sum(r["priority_counts"]["P0"] for r in results),
                "P1": sum(r["priority_counts"]["P1"] for r in results),
                "P2": sum(r["priority_counts"]["P2"] for r in results),
            },
            "categories": agg_categories,
        },
        "files": results,
        "issues": all_issues,
    }


def render_markdown(report: dict) -> str:
    """Render an executive Markdown verdict, score breakdown table, and P0/P1/P2 fix matrix."""
    overall = report["overall"]
    counts = overall["priority_counts"]
    lines = [
        "# Executive SEO Verdict",
        "",
        f"- **Target**: `{report['target']}` ({report['files_audited']} file(s) audited)",
        f"- **Overall SEO Score**: **{overall['score']}/100** (Grade **{overall['grade']}**)",
        f"- **Priority Findings**: **P0 (Critical)**: `{counts['P0']}` | **P1 (High)**: `{counts['P1']}` | **P2 (Medium)**: `{counts['P2']}`",
        "",
        "## Score Breakdown Table",
        "",
        "| Category | Weight | Score | Status |",
        "|---|---:|---:|---|",
    ]

    for key, _, _ in CATEGORY_SPECS:
        cat = overall["categories"][key]
        status = "Pass" if cat["score"] >= 85 else ("Warn" if cat["score"] >= 60 else "Fail")
        lines.append(f"| {cat['label']} | {cat['weight']}% | {cat['score']}/100 | {status} |")

    if len(report["files"]) > 1:
        lines.extend([
            "",
            "## Per-File Summary",
            "",
            "| File | Score | Grade | P0 | P1 | P2 |",
            "|---|---:|:---:|---:|---:|---:|",
        ])
        for item in report["files"]:
            c = item["priority_counts"]
            lines.append(
                f"| `{item['file']}` | {item['score']}/100 | **{item['grade']}** | {c['P0']} | {c['P1']} | {c['P2']} |"
            )

    lines.extend(["", "## Priority Fix Matrix (P0 / P1 / P2)", ""])
    if not report["issues"]:
        lines.append("All checked technical, mobile, heading, schema, image, social, and crawl gates passed with 0 issues.")
    else:
        lines.extend([
            "| Priority | File | Category | Issue | Evidence | Recommended Fix |",
            "|:---:|---|---|---|---|---|",
        ])
        cat_labels = {key: label for key, label, _ in CATEGORY_SPECS}
        for item in report["issues"]:
            ev = item["evidence"].replace("|", "\\|")
            fix = item["fix"].replace("|", "\\|")
            lines.append(
                f"| **{item['priority']}** | `{item['file']}` | {cat_labels[item['category']]} | {item['issue']} | {ev} | {fix} |"
            )

    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline zero-dependency HTML SEO & CWV quick auditor.")
    parser.add_argument("target", help="Path to an HTML file or directory containing HTML files")
    parser.add_argument("--format", choices=["md", "json"], default="md", help="Output format (default: md)")
    parser.add_argument("--json", action="store_true", help="Shorthand for --format json")
    args = parser.parse_args()

    target_path = Path(args.target)
    if not target_path.exists():
        print(f"Error: path not found: {target_path}", file=sys.stderr)
        return 1

    try:
        report = audit_target(target_path)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    fmt = "json" if args.json else args.format
    if fmt == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
