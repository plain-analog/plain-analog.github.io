"""Generate PlainAnalog Phase-1 static ecosystem badges and website cards (Python 3.9+ stdlib only).

Outputs zero-runtime-JS, pure-SVG badges carrying the G1 Family Orange Gamut A~ mark:
- Micro inline badges (24px tall) for GitHub READMEs and docs:
  `<slug>.svg` (universal slate), `<slug>-dark.svg`, `<slug>-light.svg`
- Compact website footer cards (40px tall) for partner / third-party sites:
  `card-<slug>-dark.svg`, `card-<slug>-light.svg`

Usage:
    python scripts/build_badges.py --check          # verify WCAG contrast & SVG validity in memory
    python scripts/build_badges.py --out DIR        # write badges/v1/* into DIR
"""
import argparse
from html import escape
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

SITE_URL = "https://plain-analog.github.io/"
BADGE_BASE_URL = "https://plain-analog.github.io/badges/v1/"
BRAND_BASE_URL = "https://plain-analog.github.io/brand/"

FONT_SANS = (
    "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',"
    "Arial,'PingFang SC','Microsoft YaHei',sans-serif"
)
FONT_MONO = (
    "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
)

# G1 Family Orange Gamut mark palette (envelopes RNL #e8590c, Laylark #fb923c/#c2410c, TOA #f0a050/#b85c0a, Seancer #ff9f1c)
MARK_THEMES = {
    "dark": {
        "plain": "#cbd5e1",
        "analog": "#ffffff",
        "stops": (("0", "#e8590c"), ("0.52", "#fb923c"), ("1", "#ff9f1c")),
    },
    "universal": {
        "plain": "#cbd5e1",
        "analog": "#ffffff",
        "stops": (("0", "#e8590c"), ("0.52", "#fb923c"), ("1", "#ff9f1c")),
    },
    "light": {
        "plain": "#475569",
        "analog": "#0f172a",
        "stops": (("0", "#f5961a"), ("0.50", "#e8590c"), ("1", "#c2410c")),
    },
}

# Badge surface tokens (all verified WCAG AA >= 4.5:1 via --check)
SURFACE_THEMES = {
    "dark": {
        "left_bg": "#0b1220",
        "left_text": "#e2e8f0",
        "border": "#2a384c",
        "divider": "#263447",
        "card_bg": "#0a1019",
        "card_well": "#121c2c",
        "card_well_border": "#253449",
        "card_title": "#f5f7fa",
        "card_arrow": "#8b9cb3",
    },
    "universal": {
        # High-legibility deep slate with mid-slate frame: clean on both #0d1117 and #ffffff
        "left_bg": "#0d1522",
        "left_text": "#edf2f7",
        "border": "#5c6f88",
        "divider": "#314259",
        "card_bg": "#0d1522",
        "card_well": "#152033",
        "card_well_border": "#364963",
        "card_title": "#f5f7fa",
        "card_arrow": "#9bb0c9",
    },
    "light": {
        "left_bg": "#ffffff",
        "left_text": "#1e293b",
        "border": "#cbd5e1",
        "divider": "#d8e0ea",
        "card_bg": "#ffffff",
        "card_well": "#f6f8fb",
        "card_well_border": "#dce4ee",
        "card_title": "#0f172a",
        "card_arrow": "#64748b",
    },
}

# Role accent palettes (100% anchored in the 4-tool ecosystem palette, all WCAG AA >= 4.5:1)
ACCENTS = {
    "orange": {
        "dark": {"bg": "#29170b", "fg": "#fb923c", "eyebrow": "#fb923c", "bar": "#f58220"},
        "universal": {"bg": "#29170b", "fg": "#fb923c", "eyebrow": "#fb923c", "bar": "#f58220"},
        "light": {"bg": "#fff3eb", "fg": "#b54208", "eyebrow": "#b54208", "bar": "#c2410c"},
    },
    "cyan": {
        "dark": {"bg": "#0c2231", "fg": "#74dcff", "eyebrow": "#67d8ff", "bar": "#38bdf8"},
        "universal": {"bg": "#0c2231", "fg": "#74dcff", "eyebrow": "#67d8ff", "bar": "#38bdf8"},
        "light": {"bg": "#eaf6fc", "fg": "#035d84", "eyebrow": "#036087", "bar": "#0284c7"},
    },
    "mint": {
        "dark": {"bg": "#0b2421", "fg": "#76ffda", "eyebrow": "#76ffda", "bar": "#34d399"},
        "universal": {"bg": "#0b2421", "fg": "#76ffda", "eyebrow": "#76ffda", "bar": "#34d399"},
        "light": {"bg": "#e7f7f2", "fg": "#046651", "eyebrow": "#046853", "bar": "#059669"},
    },
    "blue": {
        "dark": {"bg": "#0f1f38", "fg": "#7cb8ff", "eyebrow": "#6fadf7", "bar": "#6fadf7"},
        "universal": {"bg": "#0f1f38", "fg": "#7cb8ff", "eyebrow": "#6fadf7", "bar": "#6fadf7"},
        "light": {"bg": "#edf4fe", "fg": "#0b5cad", "eyebrow": "#0b5cad", "bar": "#0b5cad"},
    },
}

MICRO_SPECS = (
    {
        "slug": "included",
        "lang": "en",
        "left": "PlainAnalog",
        "right": "Included",
        "accent": "orange",
        "right_mono": False,
        "alt": "PlainAnalog Included",
        "role": "Projects indexed in the PlainAnalog workflow",
    },
    {
        "slug": "included-zh",
        "lang": "zh",
        "left": "PlainAnalog",
        "right": "收录",
        "accent": "orange",
        "right_mono": False,
        "alt": "PlainAnalog 收录",
        "role": "PlainAnalog 生态已收录项目",
    },
    {
        "slug": "compatible",
        "lang": "en",
        "left": "PlainAnalog",
        "right": "Compatible",
        "accent": "cyan",
        "right_mono": False,
        "alt": "PlainAnalog Compatible",
        "role": "Independent tools interoperable with PlainAnalog",
    },
    {
        "slug": "compatible-zh",
        "lang": "zh",
        "left": "PlainAnalog",
        "right": "兼容",
        "accent": "cyan",
        "right_mono": False,
        "alt": "PlainAnalog 兼容",
        "role": "与 PlainAnalog 互操作的独立工具",
    },
    {
        "slug": "pdk",
        "lang": "en",
        "left": "PlainAnalog",
        "right": "PDK",
        "accent": "mint",
        "right_mono": True,
        "alt": "PlainAnalog PDK",
        "role": "PDK packages conforming to plain-analog-pdk/1",
    },
    {
        "slug": "powered",
        "lang": "en",
        "left": "PlainAnalog",
        "right": "Powered",
        "accent": "blue",
        "right_mono": False,
        "alt": "PlainAnalog Powered",
        "role": "IC designs, labs, or benchmarks built with PlainAnalog",
    },
    {
        "slug": "powered-zh",
        "lang": "zh",
        "left": "PlainAnalog",
        "right": "设计",
        "accent": "blue",
        "right_mono": False,
        "alt": "PlainAnalog 设计",
        "role": "基于 PlainAnalog 工作流完成的电路设计或教学案例",
    },
)

CARD_EYEBROW = "PLAIN-ANALOG DESIGN FLOW"

CARD_SPECS = (
    {
        "slug": "card-included",
        "lang": "en",
        "eyebrow": CARD_EYEBROW,
        "title": "Included in PlainAnalog",
        "accent": "orange",
        "alt": "Included in PlainAnalog Design Flow",
    },
    {
        "slug": "card-included-zh",
        "lang": "zh",
        "eyebrow": CARD_EYEBROW,
        "title": "PlainAnalog 已收录",
        "accent": "orange",
        "alt": "PlainAnalog 已收录",
    },
    {
        "slug": "card-compatible",
        "lang": "en",
        "eyebrow": CARD_EYEBROW,
        "title": "Works with PlainAnalog",
        "accent": "cyan",
        "alt": "Works with PlainAnalog Design Flow",
    },
    {
        "slug": "card-compatible-zh",
        "lang": "zh",
        "eyebrow": CARD_EYEBROW,
        "title": "兼容 PlainAnalog",
        "accent": "cyan",
        "alt": "兼容 PlainAnalog",
    },
    {
        "slug": "card-powered",
        "lang": "en",
        "eyebrow": CARD_EYEBROW,
        "title": "Built with PlainAnalog",
        "accent": "blue",
        "alt": "Built with PlainAnalog Design Flow",
    },
    {
        "slug": "card-powered-zh",
        "lang": "zh",
        "eyebrow": CARD_EYEBROW,
        "title": "基于 PlainAnalog 构建",
        "accent": "blue",
        "alt": "基于 PlainAnalog 构建",
    },
)


def compute_diagonal_hinge_a(
    a_left=3.0,
    a_right=29.0,
    a_top=3.0,
    a_bot=29.0,
    left_w=4.1,
    right_w=6.2,
    top_half=2.4,
    seam_gap=2.2,
):
    """Exact C3 diagonal-slash hinge A geometry matching plain-analog-mark.svg."""
    a_cx = (a_left + a_right) / 2.0
    lx_top_out = a_cx - top_half
    lx_top_in = lx_top_out + left_w
    rx_top_out = a_cx + top_half

    s_l = (lx_top_out - a_left) / (a_top - a_bot)
    s_r = (rx_top_out - a_right) / (a_top - a_bot)

    dy_out = max(0.0, (lx_top_in + seam_gap - rx_top_out) / (s_r - s_l))
    y_rout = a_top + dy_out
    x_rout = rx_top_out + s_r * dy_out

    dy_in = (lx_top_in + seam_gap - (rx_top_out - right_w)) / (s_r - s_l)
    y_rin = a_top + dy_in
    x_rin = (rx_top_out - right_w) + s_r * dy_in

    left_leg = f"M{a_left:.2f} {a_bot:.2f}L{lx_top_out:.2f} {a_top:.2f}H{lx_top_in:.2f}L{a_left + left_w:.2f} {a_bot:.2f}Z"
    if dy_out <= 0.1:
        right_leg = (
            f"M{a_right:.2f} {a_bot:.2f}L{rx_top_out:.2f} {a_top:.2f}H{lx_top_in + seam_gap:.2f}"
            f"L{x_rin:.2f} {y_rin:.2f}L{a_right - right_w:.2f} {a_bot:.2f}Z"
        )
    else:
        right_leg = (
            f"M{a_right:.2f} {a_bot:.2f}L{x_rout:.2f} {y_rout:.2f}"
            f"L{x_rin:.2f} {y_rin:.2f}L{a_right - right_w:.2f} {a_bot:.2f}Z"
        )
    wave_d = "M1.5 17.4C5.8 17.4 6.8 13.4 11.2 13.4S17.2 21.4 21.4 21.4S26.2 17.4 30.5 17.4"
    return left_leg, right_leg, wave_d


LEFT_LEG, RIGHT_LEG, WAVE_D = compute_diagonal_hinge_a()


def _is_cjk(ch: str) -> bool:
    code = ord(ch)
    return (
        0x3000 <= code <= 0x303F
        or 0x3400 <= code <= 0x9FFF
        or 0xF900 <= code <= 0xFAFF
        or 0xFF00 <= code <= 0xFFEF
    )


def estimate_text_width(text: str, font_size: float, bold: bool = False, mono: bool = False, letter_spacing: float = 0.0) -> float:
    """Conservative text-width estimator safe across Windows/macOS/Linux fallback fonts."""
    if not text:
        return 0.0
    total = 0.0
    scale = font_size / 11.0
    weight_mul = 1.05 if bold else 1.0
    for ch in text:
        if _is_cjk(ch):
            total += 11.8 * scale
        elif mono:
            total += 6.9 * scale * weight_mul
        elif ch in "ilI1|.,:;'![]()":
            total += 3.6 * scale * weight_mul
        elif ch in "ftjr/- ":
            total += 4.5 * scale * weight_mul
        elif ch in "mwMW@":
            total += 9.5 * scale * weight_mul
        elif ch.isupper():
            total += 7.6 * scale * weight_mul
        else:
            total += 6.3 * scale * weight_mul
    if len(text) > 1 and letter_spacing:
        total += (len(text) - 1) * letter_spacing
    return total


def _srgb_channel(c_8bit: int) -> float:
    v = c_8bit / 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    """WCAG 2.1 contrast ratio between two #RRGGBB colors."""
    def lum(h: str) -> float:
        h = h.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return 0.2126 * _srgb_channel(r) + 0.7152 * _srgb_channel(g) + 0.0722 * _srgb_channel(b)

    l1, l2 = lum(hex_a), lum(hex_b)
    if l1 < l2:
        l1, l2 = l2, l1
    return (l1 + 0.05) / (l2 + 0.05)


def _stops_xml(stops) -> str:
    return "".join(f'<stop offset="{off}" stop-color="{col}"/>' for off, col in stops)


def render_micro_badge(spec: dict, theme: str) -> str:
    """Render a 24px-high Swiss-instrument micro badge SVG."""
    slug = spec["slug"]
    surf = SURFACE_THEMES[theme]
    mark = MARK_THEMES[theme]
    acc = ACCENTS[spec["accent"]][theme]

    h = 24
    icon_x = 7.0
    icon_y = 5.0
    icon_size = 14.0
    icon_scale = icon_size / 32.0

    left_text = spec["left"]
    right_text = spec["right"]
    right_mono = spec["right_mono"]

    left_text_w = estimate_text_width(left_text, 11.2, bold=True, mono=False)
    right_text_w = estimate_text_width(right_text, 11.2, bold=True, mono=right_mono)

    # Left compartment: 7px pad + 14px icon + 6px gap + text + 9px right pad
    left_text_x = icon_x + icon_size + 6.0
    split_x = round(left_text_x + left_text_w + 9.0)
    right_w = round(right_text_w + 18.0)
    total_w = split_x + right_w

    uid = f"pa-b-{slug}-{theme}".replace("/", "-")
    right_font = FONT_MONO if right_mono else FONT_SANS
    right_cx = split_x + right_w / 2.0

    # Optical vertical centering slightly differs for CJK vs Latin glyphs
    left_y = 15.8 if any(_is_cjk(c) for c in left_text) else 15.6
    right_y = 15.8 if any(_is_cjk(c) for c in right_text) else 15.6

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h}" '
        f'viewBox="0 0 {total_w} {h}" fill="none" role="img" aria-label="{escape(spec["alt"], quote=True)}">\n'
        f'  <title>{escape(spec["alt"])}</title>\n'
        f'  <defs>\n'
        f'    <clipPath id="{uid}-c"><rect x="0.5" y="0.5" width="{total_w - 1}" height="{h - 1}" rx="4.5"/></clipPath>\n'
        f'    <linearGradient id="{uid}-g" x1="1.5" y1="0" x2="30.5" y2="0" gradientUnits="userSpaceOnUse">\n'
        f'      {_stops_xml(mark["stops"])}\n'
        f'    </linearGradient>\n'
        f'    <mask id="{uid}-m" maskUnits="userSpaceOnUse" x="-4" y="-4" width="40" height="40">\n'
        f'      <rect x="-4" y="-4" width="40" height="40" fill="#fff"/>\n'
        f'      <path d="{WAVE_D}" stroke="#000" stroke-width="8.4"/>\n'
        f'    </mask>\n'
        f'  </defs>\n'
        f'  <g clip-path="url(#{uid}-c)">\n'
        f'    <rect x="0" y="0" width="{split_x}" height="{h}" fill="{surf["left_bg"]}"/>\n'
        f'    <rect x="{split_x}" y="0" width="{right_w}" height="{h}" fill="{acc["bg"]}"/>\n'
        f'    <line x1="{split_x}" y1="0" x2="{split_x}" y2="{h}" stroke="{surf["divider"]}" stroke-width="1"/>\n'
        f'  </g>\n'
        f'  <rect x="0.5" y="0.5" width="{total_w - 1}" height="{h - 1}" rx="4.5" '
        f'stroke="{surf["border"]}" stroke-width="1"/>\n'
        f'  <g transform="translate({icon_x:g},{icon_y:g}) scale({icon_scale:.4f})">\n'
        f'    <g mask="url(#{uid}-m)">\n'
        f'      <path d="{LEFT_LEG}" fill="{mark["plain"]}"/>\n'
        f'      <path d="{RIGHT_LEG}" fill="{mark["analog"]}"/>\n'
        f'    </g>\n'
        f'    <path d="{WAVE_D}" stroke="url(#{uid}-g)" stroke-width="4.2"/>\n'
        f'  </g>\n'
        f'  <text x="{left_text_x:g}" y="{left_y:g}" fill="{surf["left_text"]}" '
        f'font-family="{FONT_SANS}" font-size="11.2" font-weight="600">{escape(left_text)}</text>\n'
        f'  <text x="{right_cx:g}" y="{right_y:g}" text-anchor="middle" fill="{acc["fg"]}" '
        f'font-family="{right_font}" font-size="11.2" font-weight="600">{escape(right_text)}</text>\n'
        f'</svg>\n'
    )


def render_footer_card(spec: dict, theme: str) -> str:
    """Render a 40px-high website footer badge card SVG."""
    slug = spec["slug"]
    surf = SURFACE_THEMES[theme]
    mark = MARK_THEMES[theme]
    acc = ACCENTS[spec["accent"]][theme]

    h = 40
    eyebrow = spec["eyebrow"]
    title = spec["title"]

    eyebrow_ls = 0.55
    eyebrow_w = estimate_text_width(eyebrow, 8.4, bold=True, mono=True, letter_spacing=eyebrow_ls)
    title_w = estimate_text_width(title, 12.6, bold=True, mono=False)

    # Layout: 3px accent bar | 8px pad | 26x26 icon well | 10px gap | text block | 14px gap | 10px arrow | 12px pad
    text_x = 46.0
    content_w = max(eyebrow_w, title_w)
    arrow_x = round(text_x + content_w + 14.0)
    total_w = round(arrow_x + 22.0)

    uid = f"pa-c-{slug}-{theme}".replace("/", "-")
    eyebrow_font = FONT_MONO

    # Center 17px mark inside the 26x26 well at (10, 7) -> mark at (14.5, 11.5)
    mark_scale = 17.0 / 32.0
    arrow_y = 20.0

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{h}" '
        f'viewBox="0 0 {total_w} {h}" fill="none" role="img" aria-label="{escape(spec["alt"], quote=True)}">\n'
        f'  <title>{escape(spec["alt"])}</title>\n'
        f'  <defs>\n'
        f'    <clipPath id="{uid}-c"><rect x="0.5" y="0.5" width="{total_w - 1}" height="{h - 1}" rx="7.5"/></clipPath>\n'
        f'    <linearGradient id="{uid}-g" x1="1.5" y1="0" x2="30.5" y2="0" gradientUnits="userSpaceOnUse">\n'
        f'      {_stops_xml(mark["stops"])}\n'
        f'    </linearGradient>\n'
        f'    <mask id="{uid}-m" maskUnits="userSpaceOnUse" x="-4" y="-4" width="40" height="40">\n'
        f'      <rect x="-4" y="-4" width="40" height="40" fill="#fff"/>\n'
        f'      <path d="{WAVE_D}" stroke="#000" stroke-width="8.2"/>\n'
        f'    </mask>\n'
        f'  </defs>\n'
        f'  <g clip-path="url(#{uid}-c)">\n'
        f'    <rect x="0" y="0" width="{total_w}" height="{h}" fill="{surf["card_bg"]}"/>\n'
        f'    <rect x="0" y="0" width="3" height="{h}" fill="{acc["bar"]}"/>\n'
        f'  </g>\n'
        f'  <rect x="0.5" y="0.5" width="{total_w - 1}" height="{h - 1}" rx="7.5" '
        f'stroke="{surf["border"]}" stroke-width="1"/>\n'
        f'  <rect x="10.5" y="7.5" width="25" height="25" rx="5.5" '
        f'fill="{surf["card_well"]}" stroke="{surf["card_well_border"]}" stroke-width="1"/>\n'
        f'  <g transform="translate(14.5,11.5) scale({mark_scale:.4f})">\n'
        f'    <g mask="url(#{uid}-m)">\n'
        f'      <path d="{LEFT_LEG}" fill="{mark["plain"]}"/>\n'
        f'      <path d="{RIGHT_LEG}" fill="{mark["analog"]}"/>\n'
        f'    </g>\n'
        f'    <path d="{WAVE_D}" stroke="url(#{uid}-g)" stroke-width="4.0"/>\n'
        f'  </g>\n'
        f'  <text x="{text_x:g}" y="15.2" fill="{acc["eyebrow"]}" font-family="{eyebrow_font}" '
        f'font-size="8.4" font-weight="600" letter-spacing="{eyebrow_ls:g}">{escape(eyebrow)}</text>\n'
        f'  <text x="{text_x:g}" y="29.8" fill="{surf["card_title"]}" font-family="{FONT_SANS}" '
        f'font-size="12.6" font-weight="600">{escape(title)}</text>\n'
        f'  <path d="M{arrow_x + 2:g} {arrow_y - 3.5:g}H{arrow_x + 7.5:g}V{arrow_y + 2:g}'
        f'M{arrow_x + 7.5:g} {arrow_y - 3.5:g}L{arrow_x + 1.5:g} {arrow_y + 2.5:g}" '
        f'stroke="{surf["card_arrow"]}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>\n'
        f'</svg>\n'
    )


def check_contrast_and_svg(files: dict) -> list:
    """Validate WCAG AA >= 4.5:1 on all color pairs and XML well-formedness on all SVGs."""
    errors = []
    for theme, surf in SURFACE_THEMES.items():
        r = contrast_ratio(surf["left_text"], surf["left_bg"])
        if r < 4.5:
            errors.append(f"contrast failure: {theme} left_text on left_bg = {r:.2f} < 4.5")
        r_card = contrast_ratio(surf["card_title"], surf["card_bg"])
        if r_card < 4.5:
            errors.append(f"contrast failure: {theme} card_title on card_bg = {r_card:.2f} < 4.5")
        for acc_name, acc_themes in ACCENTS.items():
            acc = acc_themes[theme]
            r_pill = contrast_ratio(acc["fg"], acc["bg"])
            if r_pill < 4.5:
                errors.append(f"contrast failure: {acc_name}/{theme} fg on bg = {r_pill:.2f} < 4.5")
            r_eye = contrast_ratio(acc["eyebrow"], surf["card_bg"])
            if r_eye < 4.5:
                errors.append(f"contrast failure: {acc_name}/{theme} eyebrow on card_bg = {r_eye:.2f} < 4.5")

    for rel, content in sorted(files.items()):
        if not rel.endswith(".svg"):
            continue
        try:
            root = ET.fromstring(content)
        except ET.ParseError as exc:
            errors.append(f"{rel}: invalid XML ({exc})")
            continue
        if not root.tag.endswith("svg"):
            errors.append(f"{rel}: root tag is not <svg>")
    return errors


def generate_badges() -> dict:
    """Return mapping of relative dist paths (badges/v1/...) -> UTF-8 string contents."""
    out = {}
    manifest = {
        "schema": "plain-analog-badges/1",
        "site": SITE_URL,
        "base_url": BADGE_BASE_URL,
        "micro": [],
        "cards": [],
    }

    for spec in MICRO_SPECS:
        slug = spec["slug"]
        out[f"badges/v1/{slug}.svg"] = render_micro_badge(spec, "universal")
        out[f"badges/v1/{slug}-dark.svg"] = render_micro_badge(spec, "dark")
        out[f"badges/v1/{slug}-light.svg"] = render_micro_badge(spec, "light")
        manifest["micro"].append(
            {
                "slug": slug,
                "lang": spec["lang"],
                "alt": spec["alt"],
                "role": spec["role"],
                "universal": f"{BADGE_BASE_URL}{slug}.svg",
                "dark": f"{BADGE_BASE_URL}{slug}-dark.svg",
                "light": f"{BADGE_BASE_URL}{slug}-light.svg",
            }
        )

    for spec in CARD_SPECS:
        slug = spec["slug"]
        out[f"badges/v1/{slug}-dark.svg"] = render_footer_card(spec, "dark")
        out[f"badges/v1/{slug}-light.svg"] = render_footer_card(spec, "light")
        manifest["cards"].append(
            {
                "slug": slug,
                "lang": spec["lang"],
                "alt": spec["alt"],
                "dark": f"{BADGE_BASE_URL}{slug}-dark.svg",
                "light": f"{BADGE_BASE_URL}{slug}-light.svg",
            }
        )

    out["badges/v1/index.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return out


def main():
    ap = argparse.ArgumentParser(description="Generate PlainAnalog static ecosystem badges.")
    ap.add_argument("--check", action="store_true", help="Validate contrast & SVG XML without writing")
    ap.add_argument("--out", type=Path, help="Output root directory (writes badges/v1/* underneath)")
    args = ap.parse_args()

    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")

    files = generate_badges()
    errors = check_contrast_and_svg(files)
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    if args.out:
        out_root = args.out.resolve()
        for rel, content in files.items():
            target = out_root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
        print(f"wrote {len(files)} badge files into {out_root / 'badges' / 'v1'}")
    else:
        svg_count = sum(1 for k in files if k.endswith(".svg"))
        print(f"PASS: {svg_count} badge SVGs + manifest validated (0 XML errors, all WCAG AA >= 4.5:1)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
