"""Verify PlainAnalog i18n catalogs, HTML structure, internal links, and zero-NDA safety.

Usage:
    python scripts/check_i18n.py                  # format, HTML, link, and NDA checks
    python scripts/check_i18n.py --strict         # CI gate: also require 100% coverage & 0 stale keys
    python scripts/check_i18n.py --status         # print translation coverage summary
    python scripts/check_i18n.py --status --lang zh
    python scripts/check_i18n.py --files ja       # list expected catalog paths for a locale
    python scripts/check_i18n.py --extract-missing zh  # print missing keys JSON for authoring
"""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
import sys
from urllib.parse import urlsplit

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_site import BuildError, PAGES, SRC, build, load_sources  # noqa: E402
from site_i18n import (  # noqa: E402
    ENGLISH_ONLY_MESSAGES,
    LANGUAGES as DEFAULT_I18N,
    SURFACES,
    VOID,
    load as load_i18n,
)

# Public-safety / Zero-NDA patterns: commercial foundry prefixes, private IPs, local paths, secrets.
# Keep patterns generic so no confidential identifiers appear in this public repository.
NDA_PATTERNS = (
    (re.compile(r"\b(?:tsmc|umc|smic|samsung_foundry)\w*", re.I), "commercial foundry reference"),
    (re.compile(r"_stdcells\b", re.I), "proprietary stdcells suffix"),
    (re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3})\b"), "private LAN IP"),
    (re.compile(r"(?:[A-Za-z]:\\(?:Users|repositories|pdk)\\|/home/[A-Za-z0-9_-]+/pdk)", re.I), "local workstation path"),
    (re.compile(r"\b(?:sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"), "potential API key/token"),
)


class HTMLVerifier(HTMLParser):
    """Lightweight HTML5 structural checker using Python stdlib html.parser."""

    def __init__(self, filename: str):
        super().__init__(convert_charrefs=True)
        self.filename = filename
        self.stack = []
        self.errors = []
        self.ids = set()
        self.links = []  # (attr, raw_url, line)
        self.main_count = 0
        self.title_count = 0
        self.html_lang = None
        self.in_raw = None

    def handle_starttag(self, tag: str, attrs):
        tag = tag.lower()
        line = self.getpos()[0]
        attr_map = dict(attrs)
        if tag == "html":
            self.html_lang = attr_map.get("lang")
        if tag == "main":
            self.main_count += 1
        if tag == "title":
            self.title_count += 1
        elem_id = attr_map.get("id")
        if elem_id:
            if elem_id in self.ids:
                self.errors.append(f"{self.filename}:{line}: duplicate id={elem_id!r}")
            self.ids.add(elem_id)
        for attr in ("href", "src"):
            if attr in attr_map and attr_map[attr] is not None:
                self.links.append((attr, attr_map[attr], line))
        if tag not in VOID:
            self.stack.append((tag, line))

    def handle_startendtag(self, tag: str, attrs):
        tag = tag.lower()
        line = self.getpos()[0]
        attr_map = dict(attrs)
        elem_id = attr_map.get("id")
        if elem_id:
            if elem_id in self.ids:
                self.errors.append(f"{self.filename}:{line}: duplicate id={elem_id!r}")
            self.ids.add(elem_id)
        for attr in ("href", "src"):
            if attr in attr_map and attr_map[attr] is not None:
                self.links.append((attr, attr_map[attr], line))

    def handle_endtag(self, tag: str):
        tag = tag.lower()
        line = self.getpos()[0]
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(f"{self.filename}:{line}: unexpected closing </{tag}>")
            return
        top, open_line = self.stack[-1]
        if top == tag:
            self.stack.pop()
            return
        # Allow SVG elements or nested mismatches to report cleanly
        if any(t == tag for t, _ in self.stack):
            while self.stack and self.stack[-1][0] != tag:
                unclosed_tag, unclosed_line = self.stack.pop()
                self.errors.append(
                    f"{self.filename}:{unclosed_line}: unclosed <{unclosed_tag}> before </{tag}> at line {line}"
                )
            self.stack.pop()
        else:
            self.errors.append(
                f"{self.filename}:{line}: unexpected </{tag}> (open tag is <{top}> from line {open_line})"
            )

    def finalize(self):
        for tag, line in self.stack:
            self.errors.append(f"{self.filename}:{line}: unclosed <{tag}> at EOF")
        if self.title_count != 1:
            self.errors.append(f"{self.filename}: expected 1 <title>, found {self.title_count}")
        if not self.html_lang:
            self.errors.append(f"{self.filename}: missing <html lang=...>")
        if "/" in self.filename and self.main_count != 1:
            self.errors.append(f"{self.filename}: expected 1 <main>, found {self.main_count}")


def resolve_relative(from_file: str, url: str):
    """Resolve a relative href/src from a built file path to (target_file, fragment)."""
    parts = urlsplit(url)
    if parts.scheme or parts.netloc or url.startswith("//"):
        return None, None
    path = parts.path
    frag = parts.fragment
    if not path:
        return from_file, frag
    base_dir = posixpath.dirname(from_file)
    joined = posixpath.normpath(posixpath.join(base_dir, path))
    if path.endswith("/") or joined in (".", ""):
        joined = "index.html" if joined in (".", "") else posixpath.join(joined, "index.html")
    if joined.startswith(".."):
        return joined, frag
    return joined, frag


def verify_built_html_and_links(result: dict):
    errors = []
    parsed = {}
    for rel, content in sorted(result.items()):
        if not rel.endswith(".html") or not isinstance(content, str):
            continue
        parser = HTMLVerifier(rel)
        parser.feed(content)
        parser.close()
        parser.finalize()
        errors.extend(parser.errors)
        parsed[rel] = parser

    for rel, parser in sorted(parsed.items()):
        for attr, url, line in parser.links:
            if not url or url.startswith(("mailto:", "tel:", "javascript:", "data:")):
                continue
            target, frag = resolve_relative(rel, url)
            if target is None:
                continue
            if target not in result:
                # Try directory index fallback (e.g. "../en" -> "en/index.html")
                if (target + "/index.html") in result:
                    target = target + "/index.html"
                else:
                    errors.append(f"{rel}:{line}: broken relative {attr}={url!r} -> {target!r} not found")
                    continue
            if frag and target in parsed and frag not in parsed[target].ids:
                errors.append(
                    f"{rel}:{line}: broken anchor {attr}={url!r} -> id={frag!r} not found in {target}"
                )
    return errors


def inspect_locale(files: dict, code: str, i18n) -> dict:
    """Compute missing keys, stale keys, format errors, and glossary warnings for one locale."""
    report = {
        "code": code,
        "status": i18n.entries[code].get("status", "incubating"),
        "files": {},
        "messages": {"done": 0, "total": 0, "missing": [], "stale": []},
        "format_errors": [],
        "glossary_warnings": [],
    }
    en_msgs = [k for k in i18n.locales[i18n.default]["messages"] if k not in ENGLISH_ONLY_MESSAGES]
    msg_cat = i18n.catalog(code, "messages")
    report["messages"]["total"] = len(en_msgs)
    report["messages"]["done"] = sum(isinstance(msg_cat.get(k), str) for k in en_msgs)
    report["messages"]["missing"] = [k for k in en_msgs if not isinstance(msg_cat.get(k), str)]
    report["messages"]["stale"] = [k for k in msg_cat if k not in en_msgs]
    report["format_errors"].extend(i18n.catalog_errors(code, "messages"))
    report["format_errors"].extend(i18n.glossary_errors(code))

    for path, text in sorted(files.items()):
        if not (path.endswith(".html") or path.endswith(".js")):
            continue
        filtered = i18n.only(text, code)
        keys = i18n.extract_keys(filtered)
        cat = i18n.catalog(code, path)
        missing = [k for k in keys if not isinstance(cat.get(k), str)]
        stale = [k for k in cat if k not in set(keys)]
        done = len(keys) - len(missing)
        report["files"][path] = {
            "done": done,
            "total": len(keys),
            "missing": missing,
            "stale": stale,
        }
        report["format_errors"].extend(i18n.catalog_errors(code, path))
        report["glossary_warnings"].extend(i18n.glossary_avoid_hits(code, path))
    return report


def scan_nda_safety(root: Path = ROOT):
    """Verify zero commercial foundry / private infrastructure / local path leakage across repo."""
    findings = []
    skip_dirs = {".git", "dist", "__pycache__", "_design_demos"}
    self_path = Path(__file__).resolve()
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in skip_dirs for part in path.relative_to(root).parts):
            continue
        if path.resolve() == self_path:
            continue  # Skip regex definitions inside this checker itself
        if path.suffix in (".png", ".ico", ".webp", ".woff2"):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(root).as_posix()
        for lineno, line in enumerate(text.splitlines(), 1):
            for pat, reason in NDA_PATTERNS:
                m = pat.search(line)
                if m:
                    findings.append(f"{rel}:{lineno}: potential {reason}: {m.group(0)!r}")
    return findings


def print_files_for_lang(lang: str, files: dict, i18n):
    expected = [
        f"i18n/{lang}/glossary.json",
        f"i18n/{lang}/site/messages.json",
    ]
    for path in sorted(files):
        if (path.endswith(".html") or path.endswith(".js")) and i18n.extract_keys(files[path]):
            expected.append(f"i18n/{lang}/site/{path}.json")
    for rel in expected:
        state = "exists" if (ROOT / rel).is_file() else "missing"
        print(f"  [{state:7}] {rel}")


def print_status(reports: dict, lang_filter=None, as_json=False, as_md=False):
    if as_json:
        print(json.dumps(reports, indent=2, ensure_ascii=False))
        return
    codes = [lang_filter] if lang_filter else list(reports.keys())
    if as_md:
        print("| Locale | Status | Site Strings | Shared Messages | Missing | Stale | Format Errors |")
        print("| --- | --- | --- | --- | --- | --- | --- |")
        for c in codes:
            r = reports[c]
            done = sum(f["done"] for f in r["files"].values())
            tot = sum(f["total"] for f in r["files"].values())
            miss = sum(len(f["missing"]) for f in r["files"].values()) + len(r["messages"]["missing"])
            stale = sum(len(f["stale"]) for f in r["files"].values()) + len(r["messages"]["stale"])
            print(
                f"| `{c}` | {r['status']} | {done}/{tot} | "
                f"{r['messages']['done']}/{r['messages']['total']} | {miss} | {stale} | {len(r['format_errors'])} |"
            )
        return
    for c in codes:
        r = reports[c]
        done = sum(f["done"] for f in r["files"].values())
        tot = sum(f["total"] for f in r["files"].values())
        print(f"Locale {c} ({r['status']}): site-pages {done}/{tot}, site-messages {r['messages']['done']}/{r['messages']['total']}")
        for path, info in r["files"].items():
            extra = []
            if info["missing"]:
                extra.append(f"{len(info['missing'])} missing")
            if info["stale"]:
                extra.append(f"{len(info['stale'])} stale")
            note = f" ({', '.join(extra)})" if extra else ""
            print(f"  {path:24} {info['done']:3d}/{info['total']:3d}{note}")
        if lang_filter:
            if r["messages"]["missing"]:
                print(f"  missing messages: {', '.join(r['messages']['missing'])}")
            for path, info in r["files"].items():
                for k in info["missing"][:20]:
                    print(f"  MISSING [{path}]: {k}")
                for k in info["stale"][:20]:
                    print(f"  STALE   [{path}]: {k}")
            for w in r["glossary_warnings"]:
                print(f"  GLOSSARY: {w}")


def main():
    ap = argparse.ArgumentParser(description="Verify PlainAnalog i18n, HTML, links, and NDA safety.")
    ap.add_argument("--strict", action="store_true", help="Fail on any missing/stale keys or glossary warnings in published locales")
    ap.add_argument("--status", action="store_true", help="Print translation coverage report")
    ap.add_argument("--lang", help="Filter status output to one locale code")
    ap.add_argument("--json", action="store_true", help="Emit status report as JSON")
    ap.add_argument("--markdown", action="store_true", help="Emit status report as Markdown table")
    ap.add_argument("--files", metavar="LANG", help="List expected catalog files for a locale")
    ap.add_argument("--extract-missing", metavar="LANG", help="Print missing keys per source file as JSON")
    ap.add_argument("--languages", type=Path, help="Override path to languages.json")
    args = ap.parse_args()

    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")

    i18n = load_i18n(args.languages) if args.languages else DEFAULT_I18N
    files = load_sources()

    if args.files:
        print_files_for_lang(args.files, files, i18n)
        return 0

    non_en = [c for c in i18n.codes if c != i18n.default]
    reports = {c: inspect_locale(files, c, i18n) for c in non_en}

    if args.extract_missing:
        r = reports.get(args.extract_missing)
        if not r:
            print(f"unknown locale: {args.extract_missing}", file=sys.stderr)
            return 1
        out = {p: info["missing"] for p, info in r["files"].items() if info["missing"]}
        if r["messages"]["missing"]:
            out["messages"] = r["messages"]["missing"]
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if args.status:
        print_status(reports, lang_filter=args.lang, as_json=args.json, as_md=args.markdown)
        return 0

    errors = []
    warnings = []

    # 1. Validate surfaces.json
    try:
        surf = json.loads(SURFACES.read_text(encoding="utf-8"))
        if surf.get("format") != 1 or surf.get("source_language") != "en" or not isinstance(surf.get("surfaces"), list):
            errors.append("i18n/surfaces.json: malformed schema")
    except (OSError, ValueError) as exc:
        errors.append(f"i18n/surfaces.json: {exc}")

    # 2. Catalog checks
    for code, r in reports.items():
        errors.extend(r["format_errors"])
        is_pub = code in i18n.published
        miss_msgs = r["messages"]["missing"]
        stale_msgs = r["messages"]["stale"]
        if args.strict and is_pub:
            for k in miss_msgs:
                errors.append(f"i18n/{code}/site/messages.json: missing translation for {k!r}")
            for k in stale_msgs:
                errors.append(f"i18n/{code}/site/messages.json: unused/stale key {k!r}")
            for path, info in r["files"].items():
                for k in info["missing"]:
                    errors.append(f"i18n/{code}/site/{path}.json: missing key {k[:80]!r}")
                for k in info["stale"]:
                    errors.append(f"i18n/{code}/site/{path}.json: unused/stale key {k[:80]!r}")
            errors.extend(r["glossary_warnings"])
        else:
            warnings.extend(r["glossary_warnings"])

    # 3. Full build + HTML structure + internal relative links & anchors
    built_count = 0
    try:
        result = build(incubating=True, i18n=i18n)
        built_count = len(result)
        errors.extend(verify_built_html_and_links(result))
    except BuildError as exc:
        errors.append(str(exc))

    # 4. Zero-NDA / Public-Safety scan
    errors.extend(scan_nda_safety(ROOT))

    if warnings:
        for w in warnings:
            print(f"WARNING: {w}", file=sys.stderr)

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        print(f"check failed with {len(errors)} error(s)", file=sys.stderr)
        return 1

    summary_parts = []
    for code, r in reports.items():
        done = sum(f["done"] for f in r["files"].values())
        tot = sum(f["total"] for f in r["files"].values())
        summary_parts.append(f"{code}: {done}/{tot} strings, {r['messages']['done']}/{r['messages']['total']} messages")
    print(
        f"PASS: 0 errors across {built_count} built files, {len(PAGES)} pages/locale, "
        f"0 broken links, 0 NDA leaks ({'; '.join(summary_parts)})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
