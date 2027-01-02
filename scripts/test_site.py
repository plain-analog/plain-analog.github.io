"""Unit tests for PlainAnalog site builder, RNL-style i18n engine, and verifiers."""
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_badges import check_contrast_and_svg, generate_badges  # noqa: E402
from build_site import BuildError, PAGES, SRC, build  # noqa: E402
from check_i18n import inspect_locale, scan_nda_safety, verify_built_html_and_links  # noqa: E402
from site_i18n import LANGUAGES, load as load_i18n  # noqa: E402


class TestPlainAnalogSite(unittest.TestCase):
    def test_published_build_outputs_and_links(self):
        result = build(incubating=False, i18n=LANGUAGES)
        self.assertIn(".nojekyll", result)
        self.assertIn("llms.txt", result)
        self.assertIn("index.html", result)
        self.assertIn("ecosystem.html", result)
        self.assertIn("favicon.svg", result)
        self.assertIn("favicon.ico", result)
        self.assertIn("apple-touch-icon.png", result)
        for root_asset in (
            "brand/plain-analog-wordmark-dark.svg",
            "brand/plain-analog-wordmark-light.svg",
            "brand/plain-analog-wordmark-mono-black.svg",
            "brand/plain-analog-wordmark-mono-white.svg",
            "brand/plain-analog-mark.svg",
            "brand/plain-analog-mark-light.svg",
            "brand/plain-analog-avatar.svg",
            "badges/v1/index.json",
            "badges/v1/included.svg",
            "badges/v1/included-dark.svg",
            "badges/v1/included-light.svg",
            "badges/v1/included-zh.svg",
            "badges/v1/compatible-dark.svg",
            "badges/v1/compatible-zh-light.svg",
            "badges/v1/pdk-dark.svg",
            "badges/v1/powered-dark.svg",
            "badges/v1/powered-zh-light.svg",
            "badges/v1/card-included-dark.svg",
            "badges/v1/card-included-zh-light.svg",
            "badges/v1/card-powered-dark.svg",
            "showcase/ota_5t_rnl.svg",
            "showcase/ota_5t_laylark.png",
        ):
            self.assertIn(root_asset, result, f"missing root asset {root_asset}")
        self.assertEqual(PAGES, ("index.html", "ecosystem.html"))
        mini_pat = re.compile(r"\bmini\b", re.I)
        stale_hashes = (
            "22f0a734", "18cda314", "613d9beb", "04f02313", "95064a79",
            "e58b65e0", "8d1d8ec8", "7acedfce",
            "e9c5c4018", "096424a57", "6c34bc9ac", "75c121bc8", "eb4058bab",
            "91e786c2", "08e772c6", "1952bb5a", "7fd040c2", "910d1514", "c860acd4",
        )
        stale_versions = (
            "v0.3.3", "v0.3.1", "v0.3.0", "v0.5.0", "v0.6.1",
            "v0.7.0", "v0.7.1", "core-v0.7.1", "viewer-v0.7.1", "viewer-v0.7.2",
            "v0.2.2", "v0.4.1", "v0.4.2", "client/v0.4.2", "v0.2.1",
            "viewer-v0.1.3", "0.1.3", "v0.1.0-20261231", "pdks v0.4.0", "pa-verify 0.2.0",
        )
        stale_old_tools_pat = re.compile(r"v0\.1\.0-20270101(?:\.\d+)?|v0\.1\.0-20270102(?!\.4)")
        stale_pdk_v040_pat = re.compile(r"(?<!osdi-)v0\.4\.0")
        new_hashes = (
            "ifc_21cf1240c1bc6dc6a1df32c5a24e9cab84c349b6",
            "ckt_eed5b14121559a5059219a5aeacc9a4e2024c7f1",
            "tbn_54ae9d7d3a2327389146f0d499c24f7d6889d2e4",
            "tpl_dbb9d4304c272893c24b467c6947d8bb9bdf6479",
            "lay_d9a871c2c6b700746f41b89b8e07bf884bcaf3aa",
            "lay_d80fcb77a85caa1f5519cebb726ee48bb996a495",
            "evd_68469b73f9aba6e0505677f80d10ed9a0212f700",
            "evd_9f229720665f993a730c2ce5a7bbb9e5fc90fbb7",
            "evd_221476107e7b408e6760fbc546737ca9c99daf0a",
        )
        self.assertNotIn("mock-cmos", result["llms.txt"].lower())
        self.assertNotIn("klayout", result["llms.txt"].lower())
        self.assertIsNone(mini_pat.search(result["llms.txt"]), "retired 'mini' PDK leaked into llms.txt")
        self.assertIn("mock180", result["llms.txt"])
        self.assertIn("pa-verify", result["llms.txt"])
        self.assertIn("stdcells/", result["llms.txt"])
        self.assertIn("verification/pex/stack.json", result["llms.txt"])
        for h in new_hashes:
            self.assertIn(h, result["llms.txt"])
        for old_hash in stale_hashes:
            self.assertNotIn(old_hash, result["llms.txt"])
        for old_ver in stale_versions:
            self.assertNotIn(old_ver, result["llms.txt"])
        self.assertIsNone(stale_old_tools_pat.search(result["llms.txt"]))
        self.assertIsNone(stale_pdk_v040_pat.search(result["llms.txt"]))
        for url in (
            "https://true-openaccess.github.io/toa",
            "https://rich-netlist.github.io/rnl/",
            "https://layout-lark.github.io/laylark",
            "https://many-question.github.io/seancer/",
            "v0.1.0-20270102.4",
            "v0.3.4",
            "viewer-v0.1.4",
            "core-v0.7.2",
            "viewer-v0.7.3",
            "core-v0.2.4",
            "viewer-v0.2.4",
            "client/v0.4.4",
            "seancer-client-skill-v0.4.4.tar.gz",
            "pa-verify 0.30.14",
            "pv-engine-v0.30.14-r2",
            "ngspice-osdi-v0.4.0",
            "psp103.osdi",
            "NGSPICE_OSDI_DIR",
            "pdks v0.6.2",
            "openpdk@e1d7db8",
            "OpenSTD@8a67aa5",
            "open_pdks 1.0.620",
            "volare@c6d73a3",
            "IHP-Open-PDK@8437402",
            "BSIM4.8.1",
            "BWP12T",
            "40.03 dB",
            "40.23 MHz",
            "23.96 fF",
            "0.13 MiB",
            "147 MiB",
            "206 MiB",
            "477 MiB",
            "226 MiB",
            "check-updates",
            "upgrade --latest",
            "ihp_sg13g2",
            "lay_32e5d9c80c33c6dec4e44de46f7bbffe621e1bdd",
            "plain-core",
            "open-sim",
            "open-pv",
            "remote-eda",
            "toolbox-adc",
            "ADCToolbox",
            "compatible.json",
            "Analog Canvas",
            "list-toolboxes",
            "list-compatible",
            "--profile core",
            "-core",
            "-full",
            "*-complete.tar.gz",
        ):
            self.assertIn(url, result["llms.txt"])
        self.assertNotIn("install --mode auto --profile minimal", result["llms.txt"])
        self.assertNotIn("upcoming", result["llms.txt"].lower())

        org_readme = (ROOT / "docs/org-profile-readme.md").read_text(encoding="utf-8")
        self.assertNotIn("mock-cmos", org_readme.lower())
        self.assertNotIn("klayout", org_readme.lower())
        for old_ver in stale_versions:
            self.assertNotIn(old_ver, org_readme)
        self.assertIsNone(stale_old_tools_pat.search(org_readme))
        self.assertIsNone(stale_pdk_v040_pat.search(org_readme))
        for old_hash in stale_hashes:
            self.assertNotIn(old_hash, org_readme)
        self.assertIsNone(mini_pat.search(org_readme), "retired 'mini' PDK leaked into org-profile-readme.md")
        self.assertNotIn("What PlainAnalog Is NOT", org_readme, "duplicate org README mirror should not be kept here")
        for token in (
            "https://github.com/plain-analog/.github/blob/main/profile/README.md",
            "sync_profile_readme.py",
            "sync-profile-readme.yml",
            "manifest.json",
            "compatible.json",
        ):
            self.assertIn(token, org_readme)

        vh_pat = re.compile(r"\b\d+(?:\.\d+)?(?:s|d|l)?vh\b")
        for code in ("en", "zh"):
            for page in PAGES:
                key = f"{code}/{page}"
                self.assertIn(key, result, f"missing built page {key}")
            html = result[f"{code}/index.html"]
            self.assertIn(f"{code}/assets/site.css", result)
            self.assertIn(f"{code}/assets/languages.css", result)
            self.assertIn(f"{code}/assets/site.js", result)
            self.assertIn(f"{code}/assets/brand/plain-analog-mark.svg", result)
            self.assertIn(f"{code}/assets/showcase/ota_5t_rnl.svg", result)
            self.assertIn(f"{code}/assets/showcase/ota_5t_laylark.png", result)

            # Lean 3-section page with compact dual showcase, live upstream URLs, zero stale refs
            self.assertNotIn('id="proof"', html)
            self.assertIn("ota_5t_rnl.svg", html)
            self.assertIn("ota_5t_laylark.png", html)
            self.assertIn("mock180", html)
            self.assertIn("ihp_sg13g2", html)
            self.assertIn("OSDI", html)
            self.assertIn("BSIM4.8.1", html)
            self.assertIn("BWP12T", html)
            self.assertIn("v0.1.0-20270102.4", html)
            self.assertIn("check-updates", html)
            self.assertIn("upgrade --latest", html)
            self.assertIsNone(stale_old_tools_pat.search(html))
            self.assertIsNone(stale_pdk_v040_pat.search(html))
            self.assertIn("project-template v0.1.0", html)
            self.assertIn("static.cloudflareinsights.com/beacon.min.js", html)
            self.assertIn("9351cee1c3704549b47f0a52f45201c4", html)
            self.assertIn("pa-verify", html)
            self.assertIn("DRC/LVS/PEX", html)
            self.assertIn("stdcells/", html)
            self.assertIn("9 PDKs", html)
            self.assertNotIn("8 PDKs", html)
            self.assertIn("plain-core", html)
            self.assertIn("--profile core", html)
            self.assertIn("-core", html)
            self.assertIn("-full", html)
            self.assertIn("list-toolboxes", html)
            self.assertNotIn("--profile minimal", html)
            self.assertNotIn("minimal profile", html.lower())
            self.assertIn("tpl_dbb9d4304c272893c24b467c6947d8bb9bdf6479", html)
            self.assertIn("ckt_eed5b141", html)
            self.assertIn("lay_d80fcb77", html)
            for old_hash in stale_hashes:
                self.assertNotIn(old_hash, html)
            for old_ver in stale_versions:
                self.assertNotIn(old_ver, html)
            self.assertIn("INSTALL_FOR_AGENTS.md", html)
            self.assertIn("CONVERT_PDK_FOR_AGENTS.md", html)
            for url in (
                "https://true-openaccess.github.io/toa",
                "https://rich-netlist.github.io/rnl/",
                "https://layout-lark.github.io/laylark",
                "https://many-question.github.io/seancer/",
                "https://github.com/layout-lark/laylark",
                "https://github.com/many-question/seancer",
                "v0.3.4",
                "viewer-v0.1.4",
                "v0.7.2",
                "viewer-v0.7.3",
                "v0.2.4",
                "viewer-v0.2.4",
                "v0.4.4",
                "v0.6.2",
            ):
                self.assertIn(url, html)
            self.assertNotIn("klayout", html.lower())
            self.assertNotIn("mock-cmos", html.lower())
            self.assertNotIn("upcoming", html.lower())
            self.assertIsNone(mini_pat.search(html), f"retired 'mini' PDK leaked into {code}/index.html")

            # Zero viewport-height units in built CSS for clean headless preview rendering
            for css_name in ("site.css", "languages.css"):
                self.assertIsNone(
                    vh_pat.search(result[f"{code}/assets/{css_name}"]),
                    f"viewport height unit found in {code}/assets/{css_name}",
                )

        # Zero translation-notice or ai-notice banners on 100%-translated published zh pages
        self.assertNotIn("translation-notice", result["zh/index.html"])
        self.assertNotIn("ai-notice", result["zh/index.html"])
        self.assertNotIn("ai-notice", result["en/index.html"])
        self.assertNotIn("translation-notice", result["zh/ecosystem.html"])
        self.assertNotIn("ai-notice", result["zh/ecosystem.html"])
        self.assertNotIn("ai-notice", result["en/ecosystem.html"])

        # Ecosystem catalog page assertions (both EN and ZH)
        for code in ("en", "zh"):
            eco = result[f"{code}/ecosystem.html"]
            self.assertIn('aria-current="page"', eco)
            self.assertIn("index.html", eco)
            self.assertIn("9351cee1c3704549b47f0a52f45201c4", eco)
            for token in (
                "v0.1.0-20270102.4", "pdks v0.6.2", "ngspice-osdi-v0.4.0", "OSDI",
                "pv-engine-v0.30.14-r2",
                "plain-core", "open-sim", "open-pv", "remote-eda", "viewers", "toolbox-adc",
                "toa", "rnl", "laylark", "ngspice", "pa-verify", "seancer", "ADCToolbox",
                "toa-viewer", "rnl-viewer", "laylark-viewer", "Analog Canvas",
                "0.3.4", "0.7.2", "core-v0.7.2", "0.7.3", "viewer-v0.7.3", "0.2.4", "0.30.14", "0.4.4", "client/v0.4.4", "0.1.4", "0.9.4", "0.17.186",
                "openpdk@e1d7db8", "OpenSTD@8a67aa5", "open_pdks 1.0.620", "volare@c6d73a3", "IHP-Open-PDK@8437402",
                "BSIM4.8.1", "BWP12T", "<code>mf</code>",
                "https://github.com/plain-analog/pdks/releases/tag/v0.6.2",
                "MIT", "BSD-3-Clause", "GPL-3.0-or-later", "Apache-2.0", "AGPL-3.0-only",
                "mock180", "mock130", "sky130A", "gf180mcuD", "ihp_sg13g2",
                "https://github.com/KLayout/klayout",
                "https://github.com/ted-team/openpdk",
                "https://github.com/google/skywater-pdk",
                "https://github.com/google/gf180mcu-pdk",
                "https://github.com/RTimothyEdwards/open_pdks",
                "https://github.com/IHP-GmbH/IHP-Open-PDK",
                "https://github.com/Arcadia-1/ADCToolbox",
                "https://github.com/cascode-ai/analog-canvas",
                "https://github.com/plain-analog/tools/blob/main/compatible.json",
                "row-included", "row-compatible", "row-coming-soon", "cat-group-row",
                "Coming soon", "open-em",
                "data-catalog-filters",
            ):
                self.assertIn(token, eco, f"missing {token!r} in {code}/ecosystem.html")
            for old_ver in stale_versions:
                self.assertNotIn(old_ver, eco, f"stale {old_ver!r} in {code}/ecosystem.html")
            self.assertIsNone(stale_old_tools_pat.search(eco))
            self.assertIsNone(stale_pdk_v040_pat.search(eco))
            pdk_tbody_match = re.search(r'<section[^>]*id="pdks".*?<tbody>(.*?)</tbody>', eco, re.S)
            self.assertIsNotNone(pdk_tbody_match, f"missing #pdks tbody in {code}/ecosystem.html")
            self.assertNotIn("0.6.2", pdk_tbody_match.group(1), "pack version 0.6.2 must not repeat inside PDK rows")
            self.assertNotIn("0.6.1", pdk_tbody_match.group(1), "stale 0.6.1 inside PDK rows")
            self.assertNotIn("0.5.0", pdk_tbody_match.group(1), "stale 0.5.0 inside PDK rows")
            self.assertNotIn("0.4.0", pdk_tbody_match.group(1), "stale 0.4.0 inside PDK rows")
            for src_block in re.findall(r'<div class="src-cell">(.*?)</div>', eco, re.S):
                self.assertNotIn("plain-analog/tools", src_block)
                self.assertNotIn("plain-analog/pdks", src_block)
            self.assertEqual(eco.count("roll-auto"), 8)
            self.assertEqual(eco.count("roll-manual"), 7)
            self.assertEqual(eco.count("row-compatible"), 1)
            self.assertEqual(eco.count("roll-ext"), 1)
            self.assertEqual(eco.count("row-coming-soon"), 1)
            self.assertNotIn("VACASK", eco)
            self.assertIn("ecosystem.html", result[f"{code}/index.html"])

        self.assertIn("ecosystem.html", result["llms.txt"])

        # All HTML and relative links/anchors valid
        errors = verify_built_html_and_links(result)
        self.assertEqual(errors, [])

    def test_zh_catalog_complete_and_clean(self):
        from build_site import load_sources

        files = load_sources()
        rep = inspect_locale(files, "zh", LANGUAGES)
        self.assertEqual(rep["format_errors"], [])
        self.assertEqual(rep["glossary_warnings"], [])
        self.assertEqual(rep["messages"]["missing"], [])
        self.assertEqual(rep["messages"]["stale"], [])
        for path, info in rep["files"].items():
            self.assertEqual(info["missing"], [], f"missing keys in {path}")
            self.assertEqual(info["stale"], [], f"stale keys in {path}")

    def test_incubating_third_locale_extensibility(self):
        """Adding an incubating locale (e.g., ja) works with zero template edits."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            cfg = json.loads((ROOT / "i18n/languages.json").read_text(encoding="utf-8"))
            cfg["languages"].append(
                {
                    "code": "ja",
                    "name": "日本語",
                    "short": "日本語",
                    "html_lang": "ja",
                    "matches": ["ja"],
                    "status": "incubating",
                    "names": {"en": "Japanese"},
                    "nav_breakpoint": 760,
                }
            )
            cfg_path = tmp_dir / "languages.json"
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
            (tmp_dir / "ja" / "site").mkdir(parents=True)
            (tmp_dir / "ja" / "site" / "index.html.json").write_text(
                json.dumps({"Prompt 01 · Install": "プロンプト 01 · インストール"}, ensure_ascii=False),
                encoding="utf-8",
            )

            i18n_ext = load_i18n(cfg_path)
            pub = build(incubating=False, i18n=i18n_ext)
            self.assertNotIn("ja/index.html", pub)
            self.assertNotIn("../ja/", pub["en/index.html"])

            inc = build(incubating=True, i18n=i18n_ext)
            self.assertIn("ja/index.html", inc)
            self.assertIn("translation-notice", inc["ja/index.html"])
            self.assertIn("not yet available in Japanese", inc["ja/index.html"])
            self.assertIn('data-language="ja"', inc["ja/index.html"])
            self.assertNotIn('data-language="ja"', inc["en/index.html"])
            self.assertEqual(verify_built_html_and_links(inc), [])

    def test_rejects_inline_non_english_tag_in_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_copy = Path(tmp) / "src"
            shutil.copytree(SRC, src_copy)
            idx = src_copy / "index.html"
            text = idx.read_text(encoding="utf-8")
            idx.write_text(
                text.replace("<en>Prompt 01 · Install</en>", "<zh>提示词 01 · 安装</zh><en>Prompt 01 · Install</en>", 1),
                encoding="utf-8",
            )
            with self.assertRaises(BuildError) as ctx:
                build(incubating=True, i18n=LANGUAGES, src_dir=src_copy)
            self.assertIn("inline non-English translation", str(ctx.exception))

    def test_verifier_catches_broken_link_and_anchor(self):
        sample = {
            "en/index.html": (
                '<!doctype html><html lang="en"><head><title>T</title></head>'
                '<body><main><a href="missing.html">x</a><a href="#nope">y</a></main></body></html>'
            )
        }
        errs = verify_built_html_and_links(sample)
        self.assertTrue(any("missing.html" in e for e in errs))
        self.assertTrue(any("#nope" in e for e in errs))

    def test_badges_contrast_and_xml(self):
        badges = generate_badges()
        self.assertEqual(check_contrast_and_svg(badges), [])
        manifest = json.loads(badges["badges/v1/index.json"])
        self.assertEqual(manifest["schema"], "plain-analog-badges/1")
        self.assertGreaterEqual(len(manifest["micro"]), 7)
        self.assertGreaterEqual(len(manifest["cards"]), 6)

    def test_zero_nda_leakage(self):
        self.assertEqual(scan_nda_safety(ROOT), [])


if __name__ == "__main__":
    unittest.main()
