<p align="left">
  <a href="https://plain-analog.github.io/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://plain-analog.github.io/brand/plain-analog-wordmark-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="https://plain-analog.github.io/brand/plain-analog-wordmark-light.svg">
      <img alt="PlainAnalog" src="https://plain-analog.github.io/brand/plain-analog-wordmark-dark.svg" height="40">
    </picture>
  </a>
</p>

# PlainAnalog Website (`plain-analog.github.io`)

The multi-language static quick-entry website and `/llms.txt` portal for the **PlainAnalog** open plain-text analog & mixed-signal (AMS) IC design workflow ecosystem, published at [https://plain-analog.github.io/](https://plain-analog.github.io/).

- **Canonical repository language**: English (`README.md`, scripts, templates, `site/src/`, `docs/`, and `llms.txt`).
- **Published website locales**: English (`en`, canonical) and Simplified Chinese (`zh`), built from one canonical HTML/JS source tree using the JSON-catalog i18n architecture adapted from [Rich Netlist (RNL)](https://github.com/rich-netlist/rnl).
- **Zero-bloat build**: Python 3.9+ standard library only (no Node/npm build toolchain required).

## Repository Layout

```text
plain-analog.github.io/
├── .github/workflows/pages.yml   # CI check (unit tests, strict i18n, HTML, links, NDA) + Pages deploy
├── docs/
│   ├── brand-and-badges.md       # P4 x G1 brand assets & drop-in ecosystem badge snippets
│   └── org-profile-readme.md     # Pointer to canonical org profile README in plain-analog/.github
├── i18n/
│   ├── README.md                 # Translator & locale-maintainer guide
│   ├── languages.json            # Single locale registry (codes, fonts, breakpoints, EN shared messages)
│   ├── surfaces.json             # Translatable and intentionally English-only surfaces
│   └── zh/
│       ├── glossary.json         # Normative-English -> Simplified Chinese terminology checks
│       └── site/                 # Per-file JSON translation catalogs (100% coverage)
├── scripts/
│   ├── site_i18n.py              # Locale registry, <en> group engine, catalog & leak validator
│   ├── build_badges.py           # Static ecosystem badge generator -> dist/badges/v1/ (WCAG AA checked)
│   ├── build_site.py             # Deterministic static site generator -> dist/
│   ├── check_i18n.py             # i18n coverage, format, link, HTML, and safety checker
│   ├── serve.py                  # Local build + HTTP preview server
│   └── test_site.py              # Unit tests for builder, badges, i18n engine, and incubating locales
├── site/src/
│   ├── index.html                # Lean 3-section landing page: AI agent prompts, 4 repos, human quick start
│   ├── llms.txt                  # English-only plain-text index for AI agents (published at /llms.txt)
│   └── assets/                   # Shared CSS, JS, pure-vector brand SVGs, favicon
├── LICENSE                       # MIT (code/scripts) + CC-BY-4.0 (docs/content)
└── README.md
```

## Quick Start (Build, Check & Preview Locally)

Requires Python 3.9 or newer (standard library only):

```bash
# Build all published locales into dist/
python scripts/build_site.py

# Run strict i18n, HTML structure, internal-link, and public-safety verification
python scripts/check_i18n.py --strict

# Print a translation coverage report
python scripts/check_i18n.py --status

# Run unit tests
python -m unittest discover -s scripts -p "test_*.py" -v

# Build and serve locally at http://127.0.0.1:8000/
python scripts/serve.py
```

### Build Outputs (`dist/`, gitignored)

- `dist/index.html` — Root locale router (saved choice -> browser `navigator.languages` -> `en/`, with `<noscript>` fallback to `en/` and `hreflang` alternates).
- `dist/en/` and `dist/zh/` — Complete localized landing page and assets for each published locale.
- `dist/brand/` and `dist/favicon.svg` — Locale-independent pure-vector brand assets (`wordmark`, `mark`, `avatar`).
- `dist/badges/v1/` — Static drop-in ecosystem badges (`included`, `compatible`, `pdk`, `powered`, `card-*`, plus `index.json`). See [docs/brand-and-badges.md](docs/brand-and-badges.md).
- `dist/llms.txt` — Plain-text English agent entrypoint.
- `dist/.nojekyll` — Instructs GitHub Pages to serve the static output verbatim.

## i18n Architecture & Adding a New Locale

PlainAnalog uses RNL's single-source, JSON-catalog i18n workflow:

1. `site/src/` holds **English only**, with translatable spans wrapped in `<en>...</en>` (or `<en ctx=name>...</en>` for context disambiguation). Writing non-English tags directly inside `site/src/` fails the build.
2. Each locale keeps its translations in `i18n/<lang>/site/<source-path>.json` (keyed by whitespace-normalized English text), shared UI strings in `i18n/<lang>/site/messages.json`, and terminology rules in `i18n/<lang>/glossary.json`.
3. Registering a new locale (`ja`, `de`, `fr`, `ko`, `es`, `zh-hant`, etc.) requires **zero template edits**: add one entry to `i18n/languages.json` with `"status": "incubating"`, run `python scripts/check_i18n.py --files <lang>`, preview with `python scripts/build_site.py --incubating`, and switch `"status"` to `"published"` once reviewed.

See [i18n/README.md](i18n/README.md) for format rules, font presets, and glossary guidelines.

## License

- **Code, build scripts, stylesheets, and client JavaScript** (`scripts/`, `site/src/assets/*.css`, `site/src/assets/*.js`): [MIT License](LICENSE).
- **Website prose, documentation, diagrams, and translations** (`site/src/*.html`, `site/src/llms.txt`, `i18n/`, `docs/`): [Creative Commons Attribution 4.0 International (CC-BY-4.0)](LICENSE).
