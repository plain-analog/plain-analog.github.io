"""Build the PlainAnalog multi-language static site into dist/ (Python 3.9+ stdlib only).

Usage:
    python scripts/build_site.py                 # build published locales into dist/
    python scripts/build_site.py --check         # validate sources & build in memory only
    python scripts/build_site.py --out DIR       # write built site into DIR
    python scripts/build_site.py --incubating    # also build incubating locales
"""
import argparse
from html import escape
import json
from pathlib import Path
import re
import shutil
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_badges import generate_badges  # noqa: E402
from site_i18n import (  # noqa: E402
    LANGUAGES as DEFAULT_I18N,
    SHOWN_IN_ENGLISH_BELOW,
    SITE_URL,
    load as load_i18n,
)

SRC = ROOT / "site" / "src"
DEFAULT_OUT = ROOT / "dist"
ORG_URL = "https://github.com/plain-analog"
NOTICE = "<!-- Built by scripts/build_site.py from site/src/. Edit the source, not this file. -->\n"

# Multi-page static site (+ /llms.txt + root locale routers)
PAGES = ("index.html", "ecosystem.html")

CJK = re.compile(
    "[%s]"
    % "".join(
        "%s-%s" % (chr(a), chr(b))
        for a, b in [(0x3000, 0x303F), (0x3400, 0x9FFF), (0xF900, 0xFAFF), (0xFF00, 0xFFEF)]
    )
)
MARKED = re.compile(r'<(\w+)\b[^>]*?\blang="([^"]*)"[^>]*>((?:(?!\blang=").)*?)</\1>', re.S)
LANG_ATTRIBUTE = re.compile(r'\blang="([^"]*)"')
SCRIPT_TAG = re.compile(r'<script src="assets/([\w.-]+\.js)"></script>')
UNRESOLVED_TOKEN = re.compile(r"\{\{[a-z][a-z0-9_-]*\}\}")


class BuildError(Exception):
    pass


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def blank(m):
    return re.sub(r"[^\n]", " ", m.group(0))


def load_sources(src_dir: Path = SRC) -> dict:
    files = {}
    for page in PAGES:
        files[page] = (src_dir / page).read_text(encoding="utf-8")
    assets_dir = src_dir / "assets"
    if assets_dir.is_dir():
        for path in sorted(assets_dir.iterdir()):
            if path.suffix in (".css", ".js"):
                files["assets/" + path.name] = path.read_text(encoding="utf-8")
    return files


def page_scripts(files: dict):
    loads = {
        page: ["assets/" + name for name in SCRIPT_TAG.findall(files[page]) if "assets/" + name in files]
        for page in PAGES
    }
    users = {}
    for page, scripts in loads.items():
        for script in scripts:
            users.setdefault(script, []).append(page)
    return loads, {script: pages[0] for script, pages in users.items() if len(pages) == 1}


def page_coverage(files: dict, code: str, i18n) -> dict:
    loads, _ = page_scripts(files)
    result = {}
    for page, scripts in loads.items():
        counts = [i18n.coverage(files[p], code, p) for p in [page, *scripts]]
        result[page] = (sum(c[0] for c in counts), sum(c[1] for c in counts))
    return result


def check_leaks(text: str, name: str, code: str, i18n):
    names = {loc["html_lang"]: loc["name"] for loc in i18n.locales.values()}

    def language_name(m):
        return m.group(2) in names and re.sub(r"<[^>]*>|✓", "", m.group(3)).strip() == names[m.group(2)]

    masked = MARKED.sub(lambda m: blank(m) if language_name(m) else m.group(0), text)
    lines = masked.split("\n")
    errors = []
    if name.split(" ")[0].endswith(".html"):
        allowed = {i18n.locales[code]["html_lang"], i18n.locales[i18n.default]["html_lang"]}
        for m in LANG_ATTRIBUTE.finditer(masked):
            if m.group(1) in names and m.group(1) not in allowed:
                n = line_of(masked, m.start())
                errors.append(
                    f'{name}:{n}: content marked lang="{m.group(1)}" on a {code} page: {lines[n - 1].strip()[:100]}'
                )
    if code == i18n.default:
        bad = sorted({line_of(masked, m.start()) for m in CJK.finditer(masked)})
        errors += [
            f"{name}:{n}: CJK text leaked onto English page: {lines[n - 1].strip()[:100]}"
            for n in bad
        ]
    return errors


def alternate_links(page: str, i18n) -> str:
    slug = "" if page == "index.html" else page
    lines = [
        f'<link rel="alternate" hreflang="{i18n.locales[c]["html_lang"]}" href="{SITE_URL}{c}/{slug}">'
        for c in i18n.published
    ]
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}{i18n.default}/{slug}">')
    return "\n".join(lines)


def build_language(files: dict, code: str, i18n) -> dict:
    filtered = {path: i18n.only(text, code) for path, text in files.items()}
    counts = page_coverage(filtered, code, i18n)
    show_en = {page for page, (done, total) in counts.items() if total and done < SHOWN_IN_ENGLISH_BELOW * total}
    _, own_scripts = page_scripts(filtered)

    out = {
        path: i18n.localize(
            text,
            code,
            path,
            english=(path if path in PAGES else own_scripts.get(path)) in show_en,
        )
        for path, text in filtered.items()
    }
    out = {path: text.replace("{{locale-css}}", i18n.css(code)) for path, text in out.items()}

    msg_keys = (
        "nav_agents",
        "nav_repos",
        "nav_quickstart",
        "nav_ecosystem",
        "nav_pages",
        "foot_tagline",
    )

    for page in PAGES:
        slug = "" if page == "index.html" else page
        tokens = {
            "html-lang": i18n.locales[code]["html_lang"],
            "locale-code": code,
            "font-href": escape(i18n.font_url(code), quote=True),
            "language-menu": i18n.menu(code, lambda target, s=slug: f"../{target}/{s}"),
            "alternates": alternate_links(page, i18n),
            "canonical": f'<link rel="canonical" href="{SITE_URL}{code}/{slug}">',
            "translation-notice": i18n.notice(code, *counts[page]),
            "ai-translation-notice": i18n.ai_notice(code, page),
        }
        for k in msg_keys:
            tokens[k.replace("_", "-")] = escape(i18n.message(code, k))
        for key, value in tokens.items():
            out[page] = out[page].replace("{{" + key + "}}", value)

    errors = []
    for path, text in out.items():
        errors += check_leaks(text, f"{path} ({code})", code, i18n)
        for m in UNRESOLVED_TOKEN.finditer(text):
            errors.append(f"{path} ({code}):{line_of(text, m.start())}: unresolved token {m.group(0)}")
        if "<en>" in text or "</en>" in text or "<en ctx=" in text:
            errors.append(f"{path} ({code}): leftover <en> markup tag in built output")
    if errors:
        raise BuildError("\n".join(errors))

    for page in PAGES:
        out[page] = out[page].replace("<!doctype html>\n", "<!doctype html>\n" + NOTICE, 1)
    return out


def root_router(target_page: str, i18n) -> str:
    """Locale-aware entry router (saved preference -> navigator.languages -> en/)."""
    codes = i18n.published
    choices = sorted(
        [(match, code) for code in codes for match in i18n.locales[code]["matches"]],
        key=lambda item: len(item[0]),
        reverse=True,
    )
    slug = "" if target_page == "index.html" else target_page
    home_dest = f"{i18n.default}/{slug}"
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{i18n.locales[c]["html_lang"]}" href="{SITE_URL}{c}/{slug}">'
        for c in codes
    )
    links = " · ".join(
        f'<a href="{c}/{slug}" hreflang="{i18n.locales[c]["html_lang"]}" '
        f'lang="{i18n.locales[c]["html_lang"]}">{escape(i18n.locales[c]["name"])}</a>'
        for c in codes
    )
    return (
        "<!doctype html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<link rel="icon" type="image/svg+xml" href="favicon.svg?v=2">\n'
        '<link rel="icon" href="favicon.ico?v=2" sizes="any">\n'
        '<link rel="apple-touch-icon" href="apple-touch-icon.png?v=2">\n'
        "<title>PlainAnalog — Open Plain-Text Analog &amp; Mixed-Signal IC Workflow</title>\n"
        f"{alternates}\n"
        f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}{home_dest}">\n'
        "<script>\n"
        f"var codes = {json.dumps(codes)}, choices = {json.dumps(choices)}, slug = {json.dumps(slug)}, selected;\n"
        "try { selected = localStorage.getItem('plain-analog-site-language'); } catch (e) {}\n"
        "if (codes.indexOf(selected) === -1) {\n"
        "  var prefs = navigator.languages || [navigator.language || ''];\n"
        f"  selected = {json.dumps(i18n.default)};\n"
        "  outer: for (var i = 0; i < prefs.length; i++) {\n"
        "    var lang = prefs[i].toLowerCase();\n"
        "    for (var j = 0; j < choices.length; j++) {\n"
        "      var m = choices[j][0];\n"
        "      if (lang === m || lang.indexOf(m + '-') === 0) { selected = choices[j][1]; break outer; }\n"
        "    }\n"
        "  }\n"
        "}\n"
        "var to = selected + '/' + slug;\n"
        "if (location.protocol === 'file:' && !slug) to += 'index.html';\n"
        "location.replace(to + location.search + location.hash);\n"
        "</script>\n"
        f'<noscript><meta http-equiv="refresh" content="0; url={home_dest}"></noscript>\n'
        "</head>\n"
        f"<body><p>PlainAnalog: {links}</p></body>\n</html>\n"
    )


def build(incubating: bool = False, i18n=None, src_dir: Path = SRC) -> dict:
    i18n = i18n or DEFAULT_I18N
    files = load_sources(src_dir)

    errors = [
        f"site/src/{path}: inline non-English translation written beside <en>; move it into i18n/<lang>/site/{path}.json"
        for path, text in files.items()
        if any(len(i18n.parts(m.group())[0]) > 1 for m in i18n.group.finditer(text))
    ]
    errors += [
        f"i18n/languages.json: shared messages for {code} must live in i18n/{code}/site/messages.json"
        for code, entry in i18n.entries.items()
        if code != i18n.default and entry.get("messages")
    ]
    if errors:
        raise BuildError("\n".join(errors))

    for path, text in files.items():
        errors += i18n.errors(text, "site/src/" + path)
        for code in i18n.codes:
            errors += i18n.catalog_errors(code, path)
    for code in i18n.codes:
        errors += i18n.catalog_errors(code, "messages")
        errors += i18n.glossary_errors(code)
    for page in PAGES:
        if files[page].count("{{translation-notice}}") != 1:
            errors.append(f"site/src/{page} needs exactly one {{{{translation-notice}}}} marker")
        if files[page].count("</header>{{ai-translation-notice}}") != 1:
            errors.append(f"site/src/{page} needs exactly one </header>{{{{ai-translation-notice}}}} marker")
    if errors:
        raise BuildError("\n".join(errors))

    result = {}
    for code in i18n.codes:
        if code not in i18n.published and not incubating:
            continue
        prefix = code + "/"
        for path, text in build_language(files, code, i18n).items():
            result[prefix + path] = text
        assets_dir = src_dir / "assets"
        if assets_dir.is_dir():
            for asset in sorted(assets_dir.rglob("*")):
                if asset.is_file() and asset.suffix in (".svg", ".png", ".ico", ".webp"):
                    result[prefix + asset.relative_to(src_dir).as_posix()] = asset.read_bytes()

    # Locale-independent brand & showcase assets + static ecosystem badges at site root
    brand_dir = src_dir / "assets" / "brand"
    if brand_dir.is_dir():
        for asset in sorted(brand_dir.iterdir()):
            if asset.is_file() and asset.suffix in (".svg", ".png"):
                result["brand/" + asset.name] = asset.read_bytes()
    showcase_dir = src_dir / "assets" / "showcase"
    if showcase_dir.is_dir():
        for asset in sorted(showcase_dir.iterdir()):
            if asset.is_file() and asset.suffix in (".svg", ".png"):
                result["showcase/" + asset.name] = asset.read_bytes()
    for root_icon in ("favicon.svg", "favicon.ico", "apple-touch-icon.png"):
        icon_src = src_dir / "assets" / root_icon
        if icon_src.is_file():
            result[root_icon] = icon_src.read_bytes()
    for rel, content in generate_badges().items():
        result[rel] = content

    llms_src = src_dir / "llms.txt"
    if llms_src.is_file():
        llms_text = llms_src.read_text(encoding="utf-8")
        llms_text = llms_text.replace("{{site}}", SITE_URL).replace("{{org}}", ORG_URL)
        result["llms.txt"] = llms_text

    for page in PAGES:
        result[page] = root_router(page, i18n)

    result[".nojekyll"] = ""
    return result


def write_output(result: dict, out_dir: Path):
    if out_dir.exists():
        for child in out_dir.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel, content in result.items():
        target = out_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description="Build the PlainAnalog multi-language static site.")
    ap.add_argument("--check", action="store_true", help="Validate sources and build in memory without writing")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output directory (default: dist/)")
    ap.add_argument("--incubating", action="store_true", help="Also build incubating locales")
    ap.add_argument("--languages", type=Path, help="Override path to languages.json")
    args = ap.parse_args()

    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")

    i18n = load_i18n(args.languages) if args.languages else DEFAULT_I18N
    try:
        result = build(incubating=args.incubating or args.check, i18n=i18n)
    except BuildError as exc:
        print(exc, file=sys.stderr)
        print("build failed", file=sys.stderr)
        return 1

    files = load_sources()
    groups = sum(len(i18n.group.findall(text)) for text in files.values())
    if args.check:
        print(f"ok: {len(result)} outputs validated, {groups} text groups across {', '.join(i18n.codes)}")
        return 0

    out = args.out.resolve()
    write_output(result, out)
    built_langs = [c for c in i18n.codes if c in i18n.published or args.incubating]
    print(f"built {len(result)} files into {out} ({groups} text groups; locales: {', '.join(built_langs)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
