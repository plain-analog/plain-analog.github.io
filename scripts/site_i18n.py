"""Shared website locale registry, English fallback, markup, and catalog validation.

Adapted directly from Rich Netlist (RNL)'s proven static-site i18n architecture:
- site/src/ holds canonical English only; translatable spans are marked <en>...</en>
  (or <en ctx=NAME>...</en> when one English phrase needs two renderings in one file).
- Per-file translations live in i18n/<lang>/site/<path under site/src>.json, keyed by
  whitespace-normalized English (or NAME|English when ctx is set).
- Shared chrome/navigation messages live in i18n/languages.json (English) and
  i18n/<lang>/site/messages.json (non-English, keyed by message ID).
- Language-specific conditional blocks use <!--zh-CN-->...<!--/zh-CN--> (or not-zh-CN)
  in HTML and /*zh-CN*/.../*/zh-CN*/ in JS.
"""
from collections import Counter
from html import escape
import json
import os
from pathlib import Path
import re
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "i18n/languages.json"
SURFACES = ROOT / "i18n/surfaces.json"

SHOWN_IN_ENGLISH_BELOW = 0.8
SITE_URL = "https://plain-analog.github.io/"
REPO_URL = "https://github.com/plain-analog/plain-analog.github.io"
HELP_URL = f"{REPO_URL}/blob/main/i18n/README.md"
ISSUE_URL = f"{REPO_URL}/issues/new"

PLACEHOLDER = re.compile(r"\{\{?[a-z][a-z0-9_-]*\}?\}")
MARKUP_TAG = re.compile(r"<(/?[a-zA-Z][a-zA-Z0-9]*)\b")
HREF = re.compile(r'\bhref="([^"]*)"')
CONTEXT = r"(?: ctx=([a-z0-9-]+))?"
CONTEXT_KEY = re.compile(r"^[a-z0-9-]+\|")
ELEMENT = re.compile(r"<(/?)([a-zA-Z][a-zA-Z0-9]*)\b[^<>]*?(/?)>")
VOID = {
    "area", "base", "br", "col", "embed", "hr", "img",
    "input", "link", "meta", "source", "track", "wbr",
}
ENGLISH_ONLY_MESSAGES = {
    "not_translated",
    "partly_translated",
    "help_translate",
    "ai_translated",
    "report_issue",
    "terms_normative",
    "glossary",
}
GLOSSARY_KINDS = (
    ("workflow", "Workflow & Governance"),
    ("format", "Open Formats & Schemas"),
    ("circuit", "Circuit & Physical Design"),
    ("general", "General & UI Terms"),
)


def norm(text: str) -> str:
    """Normalize whitespace runs into a single ASCII space for catalog keys."""
    return " ".join(text.split())


def unclosed(text: str):
    """Return (extra_closed, extra_opened) non-void HTML elements in order."""
    opened, closed = [], []
    for close, name, alone in ELEMENT.findall(text):
        name = name.lower()
        if alone or name in VOID:
            continue
        if not close:
            opened.append(name)
        elif opened and opened[-1] == name:
            opened.pop()
        else:
            closed.append(name)
    return closed, opened


class Languages:
    def __init__(self, config: dict, catalogs=None):
        self.catalogs = [
            Path(c)
            for c in ([catalogs] if isinstance(catalogs, (str, Path)) else catalogs or [])
        ]
        self._catalogs = {}
        self.default = config["default"]
        entries = config["languages"]
        self.entries = {entry["code"]: entry for entry in entries}
        self.codes = [entry["code"] for entry in entries]
        self.published = [
            code
            for code in self.codes
            if code == self.default or self.entries[code].get("status") == "published"
        ]
        if (
            self.default != "en"
            or "en" not in self.codes
            or len(set(self.codes)) != len(self.codes)
            or any(not re.fullmatch(r"[a-z]{2,3}(?:-[a-z0-9]+)*", code) for code in self.codes)
        ):
            raise ValueError("languages.json needs unique language codes and English ('en') default")

        fallback = next(entry for entry in entries if entry["code"] == self.default)
        self.locales = {}
        for entry in entries:
            code = entry["code"]
            locale = {**fallback, **entry}
            locale["html_lang"] = entry.get("html_lang", code)
            locale["matches"] = entry.get("matches", [code])
            locale["short"] = entry.get("short", entry["name"])
            locale["fonts"] = {**fallback["fonts"], **entry.get("fonts", {})}
            cat_msgs = {
                k: v
                for k, v in self.catalog(code, "messages").items()
                if isinstance(v, str) and k not in ENGLISH_ONLY_MESSAGES
            }
            locale["messages"] = {**fallback["messages"], **entry.get("messages", {}), **cat_msgs}
            if (
                not locale["name"]
                or not isinstance(locale["nav_breakpoint"], int)
                or locale["nav_breakpoint"] < 320
                or not re.fullmatch(r"[A-Za-z0-9-]+", locale["html_lang"])
                or any(not re.fullmatch(r"[a-z0-9-]+", m) for m in locale["matches"])
                or any(not isinstance(v, str) for v in locale["messages"].values())
            ):
                raise ValueError(f"Invalid locale metadata: {code}")
            self.locales[code] = locale

        tags = "|".join(map(re.escape, self.codes))
        self.tag = re.compile(rf"</?(?:{tags})(?: ctx=[a-z0-9-]+)?>")
        body = rf"(?:(?!{self.tag.pattern}).)*?"
        block = lambda c: rf"<{re.escape(c)}(?: ctx=[a-z0-9-]+)?>{body}</{re.escape(c)}>"
        translated = "|".join(block(c) for c in self.codes if c != self.default)
        if translated:
            self.group = re.compile(rf"(?:(?:{translated})\s*)*{block(self.default)}", re.S)
        else:
            self.group = re.compile(block(self.default), re.S)
        self.block = re.compile(rf"<({tags}){CONTEXT}>({body})</\1>", re.S)

        marks = "|".join(
            sorted({re.escape(loc["html_lang"]) for loc in self.locales.values()}, key=len, reverse=True)
        )
        self.only_mark = re.compile(rf"<!--/?((?:not-)?(?:{marks}))-->|/\*/?((?:not-)?(?:{marks}))\*/")
        self.only_block = re.compile(
            rf"<!--((?:not-)?({marks}))-->(.*?)<!--/\1-->|/\*((?:not-)?({marks}))\*/(.*?)/\*/\4\*/",
            re.S,
        )

    def text(self, values: dict, code: str) -> str:
        if not isinstance(values, dict) or self.default not in values:
            raise ValueError("Localized text needs an English source")
        if any(k not in self.codes or not isinstance(v, str) for k, v in values.items()):
            raise ValueError("Localized text contains an unknown language or non-string value")
        return values.get(code, values[self.default])

    def message(self, code: str, key: str, **values) -> str:
        return self.locales[code]["messages"][key].format(**values)

    def errors(self, text: str, name: str):
        """Report malformed <en> groups or language-conditional blocks in a source file."""
        errors = []
        for match in self.group.finditer(text):
            codes = [blk[0] for blk in self.block.findall(match.group())]
            if len(set(codes)) != len(codes):
                line = text.count("\n", 0, match.start()) + 1
                errors.append(f"{name}:{line}: duplicate language in translation group")
        rest = self.group.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)
        for match in self.tag.finditer(rest):
            line = rest.count("\n", 0, match.start()) + 1
            errors.append(
                f"{name}:{line}: {match.group()} outside a translation group ending in <en>...</en>"
            )
        for match in self.only_block.finditer(text):
            inner = match.group(3) if match.group(1) else match.group(6)
            if self.only_mark.search(inner):
                line = text.count("\n", 0, match.start()) + 1
                errors.append(f"{name}:{line}: nested language-conditional block")
        rest = self.only_block.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)
        for match in self.only_mark.finditer(rest):
            line = rest.count("\n", 0, match.start()) + 1
            errors.append(f"{name}:{line}: {match.group()} without matching end mark")
        return errors

    def hidden(self, text: str, code: str):
        own = self.locales[code]["html_lang"]
        spans = []
        for m in self.only_block.finditer(text):
            mark, lang = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(5))
            if (lang == own) == mark.startswith("not-"):
                spans.append(m.span())
        return spans

    def only(self, text: str, code: str) -> str:
        hidden = set(self.hidden(text, code))
        return self.only_block.sub(
            lambda m: "" if m.span() in hidden else (m.group(3) if m.group(1) else m.group(6)),
            text,
        )

    def catalog_path(self, code: str, path: str):
        own = [folder for folder in self.catalogs if (folder / code).is_dir()][:1]
        found = [folder / code / "site" / (path + ".json") for folder in own or self.catalogs]
        return next((f for f in found if f.is_file()), found[0] if found else None)

    def glossary_path(self, code: str):
        own = [folder for folder in self.catalogs if (folder / code).is_dir()][:1]
        found = [folder / code / "glossary.json" for folder in own or self.catalogs]
        return next((f for f in found if f.is_file()), found[0] if found else None)

    def catalog(self, code: str, path: str) -> dict:
        if code == self.default or path is None or not self.catalogs:
            return {}
        if (code, path) not in self._catalogs:
            file = self.catalog_path(code, path)
            try:
                data = json.loads(file.read_text(encoding="utf-8")) if file and file.is_file() else {}
            except ValueError:
                data = None
            self._catalogs[code, path] = data if isinstance(data, dict) else {}
        return self._catalogs[code, path]

    def parts(self, group: str):
        found = self.block.findall(group)
        blocks = {code: text for code, _, text in found}
        ctx = next((c for code, c, _ in found if code == self.default), "")
        return blocks, ctx

    def key(self, blocks: dict, context: str = "") -> str:
        english = norm(blocks[self.default])
        return f"{context}|{english}" if context else english

    def extract_keys(self, text: str):
        """Return ordered unique list of catalog keys referenced by <en> groups in text."""
        seen = set()
        ordered = []
        for m in self.group.finditer(text):
            blocks, ctx = self.parts(m.group())
            k = self.key(blocks, ctx)
            if k not in seen:
                seen.add(k)
                ordered.append(k)
        return ordered

    def translation(self, blocks: dict, code: str, path: str = None, context: str = ""):
        if code in blocks:
            return blocks[code]
        value = self.catalog(code, path).get(self.key(blocks, context))
        return value if isinstance(value, str) else None

    def coverage(self, text: str, code: str, path: str = None):
        found = [self.parts(m.group()) for m in self.group.finditer(text)]
        if code == self.default:
            return len(found), len(found)
        done = sum(self.translation(blocks, code, path, ctx) is not None for blocks, ctx in found)
        return done, len(found)

    def catalog_errors(self, code: str, path: str):
        file = self.catalog_path(code, path)
        if file is None or code == self.default or not file.is_file():
            return []
        name = next(
            (file.relative_to(folder.parent).as_posix() for folder in self.catalogs if folder in file.parents),
            str(file),
        )
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except ValueError as e:
            return [f"{name}: not valid JSON: {e}"]
        if not isinstance(data, dict) or not all(isinstance(v, (str, type(None))) for v in data.values()):
            return [f"{name}: catalog must be a JSON object mapping strings to strings or null"]
        errors = []
        if path == "messages":
            en_msgs = self.locales[self.default]["messages"]
            for key, value in data.items():
                if key not in en_msgs:
                    errors.append(f"{name}: unknown message key {key!r}")
                elif key in ENGLISH_ONLY_MESSAGES and isinstance(value, str):
                    errors.append(f"{name}: system notice {key!r} must remain English-only (omit from messages.json)")
                elif isinstance(value, str):
                    if not set(PLACEHOLDER.findall(value)) <= set(PLACEHOLDER.findall(en_msgs[key])):
                        errors.append(f"{name}: {key!r}: placeholder not present in English message")
                    if unclosed(value) != unclosed(en_msgs[key]):
                        errors.append(f"{name}: {key!r}: unbalanced HTML elements compared to English")
            return errors
        for key, value in data.items():
            if not isinstance(value, str):
                continue
            where = f"{name}: {key[:60]!r}"
            english = CONTEXT_KEY.sub("", key)
            if not set(PLACEHOLDER.findall(value)) <= set(PLACEHOLDER.findall(english)):
                errors.append(f"{where}: placeholder not present in English source")
            if unclosed(value) != unclosed(english):
                errors.append(f"{where}: HTML elements do not open and close like the English source")
            if path.endswith(".js") and any(value.count(c) > english.count(c) for c in "'\"\\"):
                errors.append(f"{where}: more straight quotes or backslashes than English; use ’ “ ”")
        return errors

    def glossary_errors(self, code: str):
        if code == self.default:
            return []
        file = self.glossary_path(code)
        if file is None or not file.is_file():
            return []
        valid_kinds = {k for k, _ in GLOSSARY_KINDS}
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except ValueError as e:
            return [f"{file}: invalid JSON: {e}"]
        if not isinstance(data, dict) or data.get("language") != code or not isinstance(data.get("terms"), list):
            return [f"{file}: must be an object with language={code!r} and a terms list"]
        errors = []
        for idx, item in enumerate(data["terms"]):
            if not isinstance(item, dict) or not item.get("en") or not item.get("term"):
                errors.append(f"{file}: terms[{idx}] requires non-empty 'en' and 'term'")
                continue
            if item.get("kind") not in valid_kinds:
                errors.append(f"{file}: terms[{idx}] invalid kind {item.get('kind')!r}")
            if "avoid" in item and (
                not isinstance(item["avoid"], list) or not all(isinstance(a, str) and a for a in item["avoid"])
            ):
                errors.append(f"{file}: terms[{idx}] 'avoid' must be a list of non-empty strings")
        return errors

    def glossary_avoid_hits(self, code: str, path: str):
        """Return warnings when a catalog entry uses a glossary-avoided variant."""
        if code == self.default:
            return []
        gpath = self.glossary_path(code)
        if not gpath or not gpath.is_file():
            return []
        try:
            terms = json.loads(gpath.read_text(encoding="utf-8")).get("terms", [])
        except ValueError:
            return []
        avoid_rules = [
            (re.compile(r"\b" + re.escape(t["en"]) + r"\b", re.I), t["en"], t["term"], t.get("avoid", []))
            for t in terms
            if t.get("en") and t.get("avoid")
        ]
        hits = []
        for key, value in self.catalog(code, path).items():
            if not isinstance(value, str):
                continue
            english = CONTEXT_KEY.sub("", key)
            for pattern, en_term, preferred, avoids in avoid_rules:
                if pattern.search(english):
                    for bad in avoids:
                        if bad in value:
                            hits.append(
                                f"i18n/{code}/site/{path}.json: key {key[:50]!r} uses avoided term "
                                f"{bad!r} for {en_term!r} (prefer {preferred!r})"
                            )
        return hits

    def differences(self, english: str, value: str):
        found = []
        if Counter(MARKUP_TAG.findall(value)) != Counter(MARKUP_TAG.findall(english)):
            found.append("tags differ from English")
        if Counter(HREF.findall(value)) != Counter(HREF.findall(english)):
            found.append("hrefs differ from English")
        return found

    def localize(self, text: str, code: str, path: str = None, english: bool = False) -> str:
        def one(m):
            blocks, ctx = self.parts(m.group())
            self.text(blocks, code)
            value = None if english else self.translation(blocks, code, path, ctx)
            return blocks[self.default] if value is None else value

        return self.group.sub(one, text)

    def english_name(self, code: str) -> str:
        entry = self.entries[code]
        return (entry.get("names") or {}).get("en") or entry["name"]

    def notice(self, code: str, translated: int, total: int) -> str:
        if code == self.default or translated >= total:
            return ""
        partial = translated >= SHOWN_IN_ENGLISH_BELOW * total
        text = self.message(
            self.default,
            "partly_translated" if partial else "not_translated",
            language=self.english_name(code),
        )
        return (
            f'\n<div class="wrap translation-notice{" is-partial" if partial else ""}" '
            f'lang="{self.locales[self.default]["html_lang"]}">'
            f'<p class="note"><svg class="ico" aria-hidden="true"><use href="#i-info"/></svg>'
            f'<span>{escape(text)} '
            f'<a href="{HELP_URL}">{escape(self.message(self.default, "help_translate"))}</a>'
            f"</span></p></div>"
        )

    def ai_notice(self, code: str, page: str) -> str:
        if code == self.default or not self.entries[code].get("ai_translated"):
            return ""
        title = f"Translation ({self.english_name(code)}): {page}"
        body = f"Page: {SITE_URL}{code}/{page}\n\nWhat is wrong, and what it should say:\n"
        url = f"{ISSUE_URL}?labels=translation&title={quote(title)}&body={quote(body)}"
        return (
            f'\n<div class="ai-notice" lang="{self.locales[self.default]["html_lang"]}">'
            f'<p class="wrap"><svg class="ico" aria-hidden="true"><use href="#i-info"/></svg>'
            f'<span>{escape(self.message(self.default, "ai_translated"))} '
            f'<a href="{escape(url, quote=True)}">{escape(self.message(self.default, "report_issue"))}</a>'
            f"</span></p></div>"
        )

    def font_url(self, code: str) -> str:
        return (
            "https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600"
            "&family=IBM+Plex+Sans+Condensed:wght@500;600;700&family="
            + self.locales[code]["fonts"]["google"]
            + "&display=swap"
        )

    def css(self, code: str) -> str:
        locale = self.locales[code]
        fonts = locale["fonts"]
        return (
            f':root {{ --f-body: {fonts["body"]}; --f-disp: {fonts["display"]}; --f-mono: {fonts["mono"]}; }}\n'
            f'@media (max-width: {locale["nav_breakpoint"]}px) {{\n'
            "  .nav-links { display: none; }\n"
            "  .nav-links.is-open {\n"
            "    display: flex; position: absolute; z-index: 45; top: 100%; left: 0; right: 0; padding: 12px 24px 18px;\n"
            "    flex-direction: column; gap: 2px; max-height: 420px; overflow-y: auto;\n"
            "    border-bottom: 1px solid var(--line-2); background: var(--surface-solid); box-shadow: var(--shadow);\n"
            "  }\n"
            "  .nav-links.is-open a { padding: 10px 4px; border-bottom: 1px solid var(--line); height: auto; }\n"
            "  .nav-links.is-open a:last-child { border-bottom: none; }\n"
            "  .menu-btn { display: inline-grid; }\n"
            "}\n"
        )

    def menu(self, code: str, href) -> str:
        locale = self.locales[code]
        title = self.message(code, "language_menu")
        links = []
        for target in [c for c in self.codes if c in self.published or c == code]:
            item = self.locales[target]
            current = ' aria-current="true"' if target == code else ""
            check = "✓" if target == code else ""
            links.append(
                f'<a href="{escape(href(target), quote=True)}" hreflang="{item["html_lang"]}" '
                f'lang="{item["html_lang"]}" data-lang-link data-language="{target}"{current}>'
                f'{escape(item["name"])}<span aria-hidden="true">{check}</span></a>'
            )
        return (
            '<details class="language-menu">'
            f'<summary class="lang-link" aria-label="{escape(title, quote=True)}: {escape(locale["name"], quote=True)}">'
            f'{escape(locale["short"])}<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4"/></svg></summary>'
            f'<nav class="language-options" aria-label="{escape(title, quote=True)}">'
            + "".join(links)
            + "</nav></details>"
        )


def load(path=None) -> Languages:
    cfg = Path(path or os.environ.get("PLAIN_ANALOG_LANGUAGES", CONFIG))
    return Languages(
        json.loads(cfg.read_text(encoding="utf-8")),
        catalogs=list(dict.fromkeys([cfg.parent, ROOT / "i18n"])),
    )


LANGUAGES = load()
