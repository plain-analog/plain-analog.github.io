# i18n

Guide for translating and maintaining languages on the PlainAnalog website (`plain-analog.github.io`).

This directory adapts the JSON-catalog i18n architecture proven by [Rich Netlist (RNL)](https://github.com/rich-netlist/rnl):

- **English (`en`) is the only core source language.** Templates in `site/src/` contain English only.
- **Every other language is a translation** stored in `i18n/<lang>/`, keyed by the whitespace-normalized English source string.
- **Graceful fallback & explicit transparency:** any untranslated string falls back to English; pages below 80% coverage display in English with an English notice; pages between 80% and 99% display translated with a partial-translation notice.
- **English technical terms are normative.** Each language keeps an independent `i18n/<lang>/glossary.json` documenting its translation conventions and avoided variants.

| File | Purpose |
| --- | --- |
| [`languages.json`](languages.json) | Single locale registry: code, native name, HTML `lang`, browser `matches`, fonts, responsive `nav_breakpoint`, English shared UI messages, and `status` (`published` or `incubating`) |
| [`surfaces.json`](surfaces.json) | Inventory of translatable surfaces and intentionally English-only surfaces (`llms.txt`, repository docs, code comments) |
| `<lang>/glossary.json` | Terminology convention for `<lang>` (verified by `check_i18n.py --strict`) |
| `<lang>/site/messages.json` | Translations of the shared UI/navigation keys defined in `languages.json` |
| `<lang>/site/<path>.json` | Per-file translations for each HTML/JS source under `site/src/` (e.g., `index.html.json`, `assets/site.js.json`) |

## Checking Status & Verifying Catalogs

```bash
# Summary coverage matrix across all registered locales
python scripts/check_i18n.py --status

# Detailed report for one locale (missing, stale, format errors, glossary warnings)
python scripts/check_i18n.py --status --lang zh

# List the exact catalog files expected for a new or existing locale
python scripts/check_i18n.py --files ja

# Full CI gate: format validation, 100% published coverage, HTML, internal links, NDA safety
python scripts/check_i18n.py --strict
```

## Catalog Format Rules

A per-file catalog under `i18n/<lang>/site/` is a UTF-8 JSON object mapping whitespace-normalized English strings to their translation:

```json
{
  "Plain-text open formats": "纯文本开放格式",
  "Context disambiguation|Run": "运行",
  "Not translated yet": null
}
```

- **Values**: a translated string, `null` (not translated yet; falls back to English), or `""` (intentionally omitted).
- **Context keys**: when the same English text needs two different translations in one file, mark `<en ctx=name>Text</en>` in `site/src/` and key the catalog entry as `"name|Text"`.
- **Placeholders**: every `{placeholder}` or `{{token}}` present in the translation must exist in the English key.
- **Inline markup**: HTML tags opened/closed in a translation must balance identically to its English key. Keep code identifiers, file paths, schema names (`plain-analog-pdk/1`), and CLI flags (`--json`, `--check-level full`) verbatim.
- **JavaScript catalogs** (`assets/*.js.json`): never introduce more straight quotes (`'`, `"`) or backslashes (`\`) than the English key; use typographic quotes (`’`, `“`, `”`) instead so string literals remain valid.
- **Normative English notices**: system notices (`not_translated`, `partly_translated`, `help_translate`, `ai_translated`, `report_issue`, `terms_normative`, `glossary`) stay in English across every locale, matching RNL's policy.

## Adding a New Locale (`ja`, `de`, `fr`, `ko`, `es`, `zh-hant`, ...)

Adding a new language requires **zero changes to HTML templates or build scripts**:

1. Add an entry to `languages` in `i18n/languages.json` with `"status": "incubating"`.
2. Run `python scripts/check_i18n.py --files <lang>` to inspect the required catalog paths.
3. Create `i18n/<lang>/glossary.json`, `i18n/<lang>/site/messages.json`, and `i18n/<lang>/site/*.json`.
4. Preview locally with `python scripts/build_site.py --incubating` (incubating locales are omitted from production deploys and other locales' menus until published).
5. Once translated and reviewed by a native speaker, change `"status"` from `"incubating"` to `"published"` (or include `"ai_translated": true` until human review finishes).

### Ready-to-Drop Locale Presets

```json
{"code": "ja", "name": "日本語", "short": "日本語", "html_lang": "ja", "matches": ["ja"], "status": "incubating", "names": {"en": "Japanese"}, "nav_breakpoint": 780, "fonts": {"google": "Noto+Sans+JP:wght@400;500;700;900", "body": "\"Noto Sans JP\", \"Hiragino Sans\", \"Yu Gothic UI\", system-ui, sans-serif", "display": "\"IBM Plex Sans Condensed\", \"Noto Sans JP\", sans-serif", "mono": "\"IBM Plex Mono\", Consolas, \"Noto Sans JP\", monospace"}}
{"code": "ko", "name": "한국어", "short": "한국어", "html_lang": "ko", "matches": ["ko"], "status": "incubating", "names": {"en": "Korean"}, "nav_breakpoint": 780, "fonts": {"google": "Noto+Sans+KR:wght@400;500;700;900", "body": "\"Noto Sans KR\", \"Apple SD Gothic Neo\", \"Malgun Gothic\", system-ui, sans-serif", "display": "\"IBM Plex Sans Condensed\", \"Noto Sans KR\", sans-serif", "mono": "\"IBM Plex Mono\", Consolas, \"Noto Sans KR\", monospace"}}
{"code": "zh-hant", "name": "繁體中文", "short": "繁中", "html_lang": "zh-Hant", "matches": ["zh-tw", "zh-hk", "zh-mo", "zh-hant"], "status": "incubating", "names": {"en": "Traditional Chinese"}, "nav_breakpoint": 780, "fonts": {"google": "Noto+Sans+TC:wght@400;500;700;900", "body": "\"Noto Sans TC\", \"PingFang TC\", \"Microsoft JhengHei\", system-ui, sans-serif", "display": "\"IBM Plex Sans Condensed\", \"Noto Sans TC\", sans-serif", "mono": "\"IBM Plex Mono\", Consolas, \"Noto Sans TC\", monospace"}}
{"code": "de", "name": "Deutsch", "short": "DE", "html_lang": "de", "matches": ["de"], "status": "incubating", "names": {"en": "German"}, "nav_breakpoint": 1020}
{"code": "fr", "name": "Français", "short": "FR", "html_lang": "fr", "matches": ["fr"], "status": "incubating", "names": {"en": "French"}, "nav_breakpoint": 1020}
{"code": "es", "name": "Español", "short": "ES", "html_lang": "es", "matches": ["es"], "status": "incubating", "names": {"en": "Spanish"}, "nav_breakpoint": 1020}
```
