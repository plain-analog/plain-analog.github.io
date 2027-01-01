<p align="left">
  <a href="https://plain-analog.github.io/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://plain-analog.github.io/brand/plain-analog-wordmark-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="https://plain-analog.github.io/brand/plain-analog-wordmark-light.svg">
      <img alt="PlainAnalog" src="https://plain-analog.github.io/brand/plain-analog-wordmark-dark.svg" height="44">
    </picture>
  </a>
</p>

**Loose, open, plain-text, AI-native analog & mixed-signal (AMS) IC design workflow.**

Website: [https://plain-analog.github.io/](https://plain-analog.github.io/) · Ecosystem Catalog: [`/ecosystem.html`](https://plain-analog.github.io/ecosystem.html) · Agent Index: [`/llms.txt`](https://plain-analog.github.io/llms.txt) · Master Skill: [`skills/plain-analog/SKILL.md`](https://github.com/plain-analog/tools/blob/main/skills/plain-analog/SKILL.md) · Brand & Badges: [`docs/brand-and-badges.md`](https://github.com/plain-analog/plain-analog.github.io/blob/main/docs/brand-and-badges.md)

---

## Positioning

PlainAnalog is a **loose, composable workflow proposal** built on independent plain-text open formats (`TOA 0.3`, `RNL 0.4`, `Laylark 0.2`, `Seancer`) and minimal native headless execution engines (`ngspice 47` + `ngspice-osdi-v0.4.0` OSDI plugins, unified `pa-verify 0.30.14` headless DRC/LVS/2.5D RC PEX engine) across Windows, macOS, and Linux (**zero Docker, zero WSL, zero Magic**).

### What PlainAnalog Is NOT

- **Not a monolithic Virtuoso GUI clone** trying to rebuild decades of interactive EDA suites in a browser.
- **Not a black-box "prompt-to-chip" wrapper** that bypasses SPICE physics, PVT corners, DRC, LVS, or parasitic extraction.
- **Not all-or-nothing lock-in** — adopt one format inside your existing SPICE/Virtuoso/Calibre flow, swap any simulator or verifier, or fork the full G0–G5 workflow.
- **Not a commercial/NDA PDK redistribution** — public repos carry only MIT `ted-team/openpdk` synthetic mock PDKs (`mock180` default + 5 sibling nodes `mock130`–`mock28`) and permissive open foundry PDKs (`sky130A`, `gf180mcuD`, `ihp_sg13g2`).

---

## Repositories

| Repository | Role |
| --- | --- |
| [`plain-analog/tools`](https://github.com/plain-analog/tools) | `v0.1.0-20270101.3` — Zero-binary turnkey installer (`install.sh` / `install.ps1` with default idempotent `PATH`, automatic `NGSPICE_OSDI_DIR`, and self-detecting `-core` / `-full` offline bundles), Python 3.9+ stdlib `bootstrap.py` with **6 atomic toolboxes** (`plain-core`, `open-sim`, `open-pv`, `remote-eda`, `viewers`, plus optional online-only `toolbox-adc` [`ADCToolbox v0.9.4`]), standalone CI-verified `compatible.json` (`Analog Canvas` RNL 0.4), default `--profile core` (`minimal` compatibility alias) & `--profile full` (`mock180`, `sky130A`, `gf180mcuD`, `ihp_sg13g2`), `list-toolboxes` / `list-compatible`, incremental `upgrade --toolbox`, `install-skills` (5 offline skills + online `adctoolbox-user-guide`), `ngspice 47` + `ngspice-osdi-v0.4.0` (4 bundled OSDI plugins `psp103.osdi`, `psp103_nqs.osdi`, `r3_cmc.osdi`, `mosvar.osdi` across all 5 platforms, offline `ihp_sg13g2` inverter verified), unified `pa-verify 0.30.14` (EL9-compatible zero-Qt headless `pv-engine-v0.30.14-r2` Ruby DRC/LVS + 2.5D RC `pa-verify pex`), 3 optional desktop viewers (`TOA Viewer 0.1.4`, `RNL Viewer 0.7.2`, `Laylark Viewer 0.2.4`), `doctor --json`, and 3 release tiers (`lite` 0.11 MiB, `-core` headless offline bundles 145–205 MiB, `-full` offline bundles 191–476 MiB) signed with Cosign & SLSA |
| [`plain-analog/pdks`](https://github.com/plain-analog/pdks) | `v0.4.0` — 9 normalized `plain-analog-pdk/1` packs: 6 MIT `ted-team/openpdk` full-stack synthetic PDKs (`mock180` default 1P4M 1.8V + `mock130`, `mock90`, `mock65`, `mock40`, `mock28`; 18 ngspice corners verified) + 3 Apache-2.0 zero-Magic/zero-WSL open foundry packs (`sky130A`, `gf180mcuD`, and community-contributed `ihp_sg13g2` [IHP 130 nm SiGe BiCMOS, PR #1, `0.37 MiB` complete pack, 118 symbols, TOA tech `lay_32e5d9c8...`]); all 9 ship as self-contained `*-complete.tar.gz` Release archives with pre-bundled verified SPICE models (included in every `-core` and `-full` Offline Bundle for 100% air-gapped simulation), native TOA-sealed `backend/laylark/` (`lay_<40-hex>`, `toa check .` 0 errors), unified 2.5D RC `verification/pex/stack.json`, 21 core mixed-signal digital `stdcells/` per PDK, `_template/`, `pdk.py init`, `docs/HOW_TO_BUILD_A_PDK.md`, and `docs/CONVERT_PDK_FOR_AGENTS.md` |
| [`plain-analog/project-template`](https://github.com/plain-analog/project-template) | Reference Git + TOA project layout (`AGENTS.md`, `STATE.yaml`, `project.yaml`, `scripts/run_flow.py`) and live-verified `mock180` 5T-OTA (`examples/ota-5t-mock/`: 7-corner PVT `43.70 dB` / `48.07 MHz` / `82.40°` / `38.83 µA` at `tt/27°C`, RNL `0/0/0/0`, Laylark `49/49` full assertions, `pa-verify` DRC `48/48` & LVS `MATCH`, 9 sealed TOA 0.3 objects incl. native `mock180` tech `lay`) |
| [`plain-analog/plain-analog.github.io`](https://github.com/plain-analog/plain-analog.github.io) | Quick-entry website & bilingual ecosystem catalog (`en` + `zh`, Python stdlib static build), brand/badges, showcase renders, and `/llms.txt` agent portal |

## Independent Upstream Standards

| Standard | Docs | Upstream Repository | Release (MIT) |
| --- | --- | --- | --- |
| **TOA 0.3** (Content-addressed plain-text design database & `evd`) | [true-openaccess.github.io/toa](https://true-openaccess.github.io/toa) | [`true-openaccess/toa`](https://github.com/true-openaccess/toa) | `v0.3.4` / `viewer-v0.1.4` live |
| **RNL 0.4** (Schematic intent & drawing inside SPICE/Spectre comments) | [rich-netlist.github.io/rnl](https://rich-netlist.github.io/rnl/) | [`rich-netlist/rnl`](https://github.com/rich-netlist/rnl) | `core-v0.7.1` / `viewer-v0.7.2` live |
| **Laylark 0.2** (Typed procedural layout `.lyk` → GDSII & assertions) | [layout-lark.github.io/laylark](https://layout-lark.github.io/laylark) | [`layout-lark/laylark`](https://github.com/layout-lark/laylark) | `core-v0.2.4` / `viewer-v0.2.4` live |
| **Seancer** (Optional remote simulation & verification gateway) | [many-question.github.io/seancer](https://many-question.github.io/seancer/) | [`many-question/seancer`](https://github.com/many-question/seancer) | `client/v0.4.2` live |

---

## Quick Start

### One-Command Install (Modular Toolboxes · Auto-Detects `lite` / `-core` / `-full`)

```bash
# Linux / macOS (defaults to --profile core; --profile minimal kept as compatibility alias)
git clone https://github.com/plain-analog/tools.git
cd tools
./install.sh
. "$HOME/.plain-analog/env.sh"
python3 bootstrap.py doctor --json
```

```powershell
# Windows PowerShell 5.1+ (defaults to -Profile core)
git clone https://github.com/plain-analog/tools.git
Set-Location tools
.\install.ps1
. "$env:USERPROFILE\.plain-analog\env.ps1"
python bootstrap.py doctor --json
```

- **Modular toolboxes & verified compatible catalog**: Run `python3 bootstrap.py list-toolboxes` to inspect `plain-core`, `open-sim`, `open-pv`, `remote-eda`, `viewers`, and optional online `toolbox-adc` (`ADCToolbox v0.9.4`, managed Python 3.10+ venv `pa-adc-python`), or `list-compatible` to inspect CI-verified external tools (`Analog Canvas` RNL 0.4, never bundled in `core`/`full`). Use `--toolbox plain-core,remote-eda --pdk none` (~40 MiB) for remote-cluster-only setups, `--profile full` for desktop viewers + `sky130A`/`gf180mcuD`/`ihp_sg13g2`, or `bootstrap.py upgrade --toolbox viewers` to add desktop viewers incrementally later.
- **Built-in OSDI (`ngspice-osdi-v0.4.0`, all 5 platforms)**: Bundles `psp103.osdi`, `psp103_nqs.osdi`, `r3_cmc.osdi`, and `mosvar.osdi` with automatic `NGSPICE_OSDI_DIR` export — verified offline on all 5 platforms via `ihp_sg13g2` CMOS inverter transient simulation.
- **Release tiers (`v0.1.0-20270101.3`)**: `lite` (0.11 MiB online bootstrapper), `-core` headless offline bundles (Windows 145 MiB, Linux x64 205 MiB — 57% lighter than `-full`, Linux arm64 171 MiB, macOS arm64 155 MiB, macOS x64 175 MiB; includes all 9 complete `pdks v0.4.0`), and `-full` offline bundles adding all 3 desktop viewers (Windows 191 MiB, Linux x64 476 MiB, macOS arm64 201 MiB, macOS x64 223 MiB; skipped on `linux-aarch64`).

> Pass `--no-path` (`-NoPath`) to keep shell profiles untouched; cleanly revert anytime via `bootstrap.py env --remove` or `bootstrap.py uninstall`.

### Start with an AI Coding Agent

Point Codex, Claude Code, Antigravity, OpenCode, or another coding agent at:

- **Ecosystem index**: [`https://plain-analog.github.io/llms.txt`](https://plain-analog.github.io/llms.txt)
- **Installation playbook**: [`plain-analog/tools/INSTALL_FOR_AGENTS.md`](https://github.com/plain-analog/tools/blob/main/INSTALL_FOR_AGENTS.md)
- **Master workflow skill**: [`plain-analog/tools/skills/plain-analog/SKILL.md`](https://github.com/plain-analog/tools/blob/main/skills/plain-analog/SKILL.md)
- **Project contract**: [`plain-analog/project-template/AGENTS.md`](https://github.com/plain-analog/project-template/blob/main/AGENTS.md)
- **Local PDK conversion SOP**: [`plain-analog/pdks/docs/CONVERT_PDK_FOR_AGENTS.md`](https://github.com/plain-analog/pdks/blob/main/docs/CONVERT_PDK_FOR_AGENTS.md)

### Bring Your Own Readonly PDK

Point `project.yaml` (`plain-analog-project/1`) at an external read-only directory outside Git — no proprietary models or foundry names ever enter version control.
