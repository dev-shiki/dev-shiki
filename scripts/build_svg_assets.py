#!/usr/bin/env python3
"""
Deterministic generator for dev-shiki's 5-zone GitHub Profile SVG suite.
Produces paired dark ("Warm Obsidian") and light ("Warm Alabaster") SVGs,
validating XML strictness and GitHub Camo/raw.githubusercontent.com CSP safety.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"

UI_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
MONO_FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"


def get_theme(mode: str) -> dict[str, str]:
    if mode == "dark":
        return {
            "mode": "dark",
            "bg": "#0D0F13",
            "bg_grad_end": "#0A0C10",
            "border": "#232832",
            "shine": "#FFFFFF",
            "shine_op": "0.09",
            "card": "#151921",
            "card_end": "#11151C",
            "card_border": "#262C38",
            "well": "#090B0F",
            "well_border": "#1B202B",
            "key_skirt": "#06080B",
            "key_top": "#191E28",
            "key_top_end": "#131720",
            "key_border": "#2B3240",
            "text": "#F3F2EE",
            "sub": "#9CA3AF",
            "muted": "#6B7280",
            "grid_dot": "#2A303C",
            "amber": "#F59E0B",
            "amber_bg": "#241B0B",
            "amber_border": "#543B10",
            "emerald": "#10B981",
            "emerald_text": "#34D399",
            "emerald_bg": "#0C241B",
            "emerald_border": "#194D39",
            "sky": "#38BDF8",
            "sky_bg": "#0C2130",
            "sky_border": "#1B4666",
            "coral": "#FB7185",
            "coral_bg": "#291219",
            "coral_border": "#5E2131",
            "hm_0": "#151922",
            "hm_1": "#0E4429",
            "hm_2": "#006D32",
            "hm_3": "#26A641",
            "hm_4": "#39D353",
            "hm_stroke": "#1F2532",
            "divider": "#1E232E",
        }
    return {
        "mode": "light",
        "bg": "#FAF8F4",
        "bg_grad_end": "#F3EFE8",
        "border": "#DDD8CE",
        "shine": "#FFFFFF",
        "shine_op": "0.85",
        "card": "#FFFFFF",
        "card_end": "#FAF8F5",
        "card_border": "#DFDBD2",
        "well": "#F1EEE7",
        "well_border": "#E2DDD3",
        "key_skirt": "#CFC9BD",
        "key_top": "#FFFFFF",
        "key_top_end": "#F7F5F0",
        "key_border": "#DCD7CD",
        "text": "#15171A",
        "sub": "#4B5563",
        "muted": "#78716C",
        "grid_dot": "#D6D1C7",
        "amber": "#B45309",
        "amber_bg": "#FEF3C7",
        "amber_border": "#F59E0B",
        "emerald": "#059669",
        "emerald_text": "#047857",
        "emerald_bg": "#D1FAE5",
        "emerald_border": "#6EE7B7",
        "sky": "#0284C7",
        "sky_bg": "#E0F2FE",
        "sky_border": "#7DD3FC",
        "coral": "#E11D48",
        "coral_bg": "#FFE4E6",
        "coral_border": "#FDA4AF",
        "hm_0": "#EAE6DF",
        "hm_1": "#9BE9A8",
        "hm_2": "#40C463",
        "hm_3": "#30A14E",
        "hm_4": "#216E39",
        "hm_stroke": "#DCD7CD",
        "divider": "#E3DFD7",
    }


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def outer_shell_defs(t: dict[str, str], uid: str) -> str:
    return f"""
    <linearGradient id="{uid}-bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['bg']}"/>
      <stop offset="100%" stop-color="{t['bg_grad_end']}"/>
    </linearGradient>
    <linearGradient id="{uid}-card" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['card']}"/>
      <stop offset="100%" stop-color="{t['card_end']}"/>
    </linearGradient>
    <linearGradient id="{uid}-shine" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['shine']}" stop-opacity="0"/>
      <stop offset="22%" stop-color="{t['shine']}" stop-opacity="{t['shine_op']}"/>
      <stop offset="78%" stop-color="{t['shine']}" stop-opacity="{t['shine_op']}"/>
      <stop offset="100%" stop-color="{t['shine']}" stop-opacity="0"/>
    </linearGradient>
    """


def build_hero(t: dict[str, str]) -> str:
    w, h = 846, 288
    is_dark = t["mode"] == "dark"
    glow_op = "0.08" if is_dark else "0.05"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Nanda Leo Ardana - Software Engineer">
  <defs>
    {outer_shell_defs(t, 'hero')}
    <radialGradient id="hero-glow-l" cx="0.12" cy="0.1" r="0.55">
      <stop offset="0%" stop-color="#F59E0B" stop-opacity="{glow_op}"/>
      <stop offset="100%" stop-color="#F59E0B" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="hero-glow-r" cx="0.82" cy="0.5" r="0.5">
      <stop offset="0%" stop-color="#10B981" stop-opacity="{glow_op}"/>
      <stop offset="100%" stop-color="#10B981" stop-opacity="0"/>
    </radialGradient>
    <pattern id="hero-dots" width="18" height="18" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['grid_dot']}" fill-opacity="0.55"/>
    </pattern>
    <radialGradient id="hero-dot-mask-grad" cx="0.55" cy="0.35" r="0.6">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </radialGradient>
    <mask id="hero-dot-mask">
      <rect width="{w}" height="{h}" fill="url(#hero-dot-mask-grad)"/>
    </mask>
    <filter id="term-shadow" x="-6%" y="-6%" width="112%" height="116%">
      <feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#000000" flood-opacity="{0.42 if is_dark else 0.16}"/>
    </filter>
    <clipPath id="cmd-clip">
      <rect class="cmd-reveal" x="473" y="63" width="235" height="20"/>
    </clipPath>
    <style>
      .ui {{ font-family: {UI_FONT}; }}
      .mono {{ font-family: {MONO_FONT}; }}
      @keyframes pulseDot {{
        0%, 100% {{ opacity: 0.95; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes pulseHalo {{
        0%, 100% {{ opacity: 0.28; }}
        50% {{ opacity: 0.06; }}
      }}
      @keyframes cmdType {{
        0%, 4% {{ width: 0px; }}
        22%, 94% {{ width: 235px; }}
        98%, 100% {{ width: 0px; }}
      }}
      @keyframes fadeStep1 {{
        0%, 22% {{ opacity: 0; }}
        27%, 93% {{ opacity: 1; }}
        97%, 100% {{ opacity: 0; }}
      }}
      @keyframes fadeStep2 {{
        0%, 31% {{ opacity: 0; }}
        36%, 93% {{ opacity: 1; }}
        97%, 100% {{ opacity: 0; }}
      }}
      @keyframes fadeStep3 {{
        0%, 42% {{ opacity: 0; }}
        48%, 93% {{ opacity: 1; }}
        97%, 100% {{ opacity: 0; }}
      }}
      @keyframes fadeStep4 {{
        0%, 52% {{ opacity: 0; }}
        58%, 93% {{ opacity: 1; }}
        97%, 100% {{ opacity: 0; }}
      }}
      @keyframes blinkCur {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      .dot-live {{ animation: pulseDot 3.6s ease-in-out infinite; }}
      .halo-live {{ animation: pulseHalo 3.6s ease-in-out infinite; }}
      .cmd-reveal {{ animation: cmdType 15s cubic-bezier(0.22, 1, 0.36, 1) infinite; }}
      .step-1 {{ animation: fadeStep1 15s ease-out infinite; }}
      .step-2 {{ animation: fadeStep2 15s ease-out infinite; }}
      .step-3 {{ animation: fadeStep3 15s ease-out infinite; }}
      .step-4 {{ animation: fadeStep4 15s ease-out infinite; }}
      .cur-blink {{ animation: blinkCur 1.05s steps(1) infinite; }}
      @media (prefers-reduced-motion: reduce) {{
        .dot-live, .halo-live, .cmd-reveal, .step-1, .step-2, .step-3, .step-4, .cur-blink {{
          animation: none !important;
        }}
        .cmd-reveal {{ width: 235px !important; }}
        .step-1, .step-2, .step-3, .step-4 {{ opacity: 1 !important; }}
      }}
    </style>
  </defs>

  <!-- Outer Precision Frame -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="url(#hero-bg)" stroke="{t['border']}"/>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="url(#hero-glow-l)"/>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="url(#hero-glow-r)"/>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="url(#hero-dots)" mask="url(#hero-dot-mask)"/>
  <line x1="28" y1="1" x2="{w - 28}" y2="1" stroke="url(#hero-shine)" stroke-width="1"/>

  <!-- Left Column: Live Availability Pill -->
  <rect x="32.5" y="28.5" width="318" height="25" rx="12.5" fill="{t['emerald_bg']}" stroke="{t['emerald_border']}"/>
  <circle class="halo-live" cx="47" cy="41" r="7" fill="{t['emerald']}"/>
  <circle class="dot-live" cx="47" cy="41" r="3.5" fill="{t['emerald']}"/>
  <text x="60" y="45" class="ui" font-size="11.5" font-weight="600" fill="{t['emerald_text']}">Tangerang, ID &#183; Open to Engineering Roles</text>

  <!-- Identity & Craft Statement -->
  <text x="32" y="90" class="ui" font-size="30" font-weight="800" letter-spacing="-0.7" fill="{t['text']}">Nanda Leo Ardana</text>

  <rect x="32" y="105" width="12" height="3" rx="1.5" fill="{t['amber']}"/>
  <text x="51" y="111" class="ui" font-size="13" font-weight="700" letter-spacing="0.1" fill="{t['amber']}">Software Engineer &#183; Backend, CLI &amp; Cloud Infra</text>

  <text x="32" y="140" class="ui" font-size="13" font-weight="400" fill="{t['sub']}">Building fast Go and TypeScript developer tools, MCP servers,</text>
  <text x="32" y="160" class="ui" font-size="13" font-weight="400" fill="{t['sub']}">and GitOps-managed Kubernetes platforms with full telemetry.</text>

  <!-- 3 Tactile Focus Micro-Cards -->
  <g transform="translate(32, 184)">
    <rect x="0.5" y="0.5" width="122" height="72" rx="10" fill="url(#hero-card)" stroke="{t['card_border']}"/>
    <circle cx="14" cy="18" r="3" fill="{t['amber']}"/>
    <text x="23" y="21" class="mono" font-size="9.5" font-weight="700" fill="{t['muted']}">CLI &amp; AGENTS</text>
    <text x="12" y="43" class="ui" font-size="12.5" font-weight="700" fill="{t['text']}">Go &#183; TS &#183; Py</text>
    <text x="12" y="60" class="ui" font-size="10.5" font-weight="500" fill="{t['sub']}">gh-repro &amp; 7 MCPs</text>
  </g>

  <g transform="translate(165, 184)">
    <rect x="0.5" y="0.5" width="122" height="72" rx="10" fill="url(#hero-card)" stroke="{t['card_border']}"/>
    <circle cx="14" cy="18" r="3" fill="{t['sky']}"/>
    <text x="23" y="21" class="mono" font-size="9.5" font-weight="700" fill="{t['muted']}">CLOUD INFRA</text>
    <text x="12" y="43" class="ui" font-size="12.5" font-weight="700" fill="{t['text']}">K8s &#183; Argo CD</text>
    <text x="12" y="60" class="ui" font-size="10.5" font-weight="500" fill="{t['sub']}">GitOps &amp; AWS CCP</text>
  </g>

  <g transform="translate(298, 184)">
    <rect x="0.5" y="0.5" width="122" height="72" rx="10" fill="url(#hero-card)" stroke="{t['card_border']}"/>
    <circle cx="14" cy="18" r="3" fill="{t['emerald']}"/>
    <text x="23" y="21" class="mono" font-size="9.5" font-weight="700" fill="{t['muted']}">TELEMETRY</text>
    <text x="12" y="43" class="ui" font-size="12.5" font-weight="700" fill="{t['text']}">Prom &#183; Grafana</text>
    <text x="12" y="60" class="ui" font-size="10.5" font-weight="500" fill="{t['sub']}">Loki &amp; Jaeger</text>
  </g>

  <!-- Right Column: Ghostty / macOS Terminal Product Stage (Always Rich Obsidian for Contrast) -->
  <g filter="url(#term-shadow)">
    <rect x="442.5" y="24.5" width="375" height="239" rx="11" fill="#0D1017" stroke="#283040"/>
    <path d="M443 35.5C443 29.701 447.701 25 453.5 25H806.5C812.299 25 817 29.701 817 35.5V52H443V35.5Z" fill="#151A24"/>
    <line x1="443" y1="52.5" x2="817" y2="52.5" stroke="#252C3B"/>
    <!-- macOS Traffic Lights -->
    <circle cx="460" cy="38.5" r="4.5" fill="#FF5F56"/>
    <circle cx="475" cy="38.5" r="4.5" fill="#FFBD2E"/>
    <circle cx="490" cy="38.5" r="4.5" fill="#27C93F"/>
    <text x="630" y="42" text-anchor="middle" class="mono" font-size="10.5" font-weight="600" fill="#8B949E">zsh &#8212; dev-shiki/gh-repro</text>
    <rect x="760.5" y="30.5" width="46" height="16" rx="5" fill="#0E261D" stroke="#1E4E3A"/>
    <text x="783.5" y="41.5" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" fill="#34D399">v0.2.0</text>

    <!-- Terminal Body -->
    <text x="458" y="77" class="mono" font-size="11.5" font-weight="700" fill="#10B981">$</text>
    <g clip-path="url(#cmd-clip)">
      <text x="473" y="77" class="mono" font-size="11.5" font-weight="600" fill="#F3F4F6">gh repro --run 24189031</text>
    </g>

    <g class="step-1">
      <text x="458" y="99" class="mono" font-size="10.5" fill="#8B949E">&#8594; job build-and-test (ubuntu-latest) &#183; 142 lines</text>
    </g>

    <g class="step-2">
      <text x="458" y="119" class="mono" font-size="10.5" font-weight="600" fill="#FB7185">&#10005; FAIL  internal/runner/parser_test.go:84</text>
    </g>

    <!-- Synthesized Reproducer Output Box -->
    <g class="step-3">
      <rect x="457.5" y="133.5" width="345" height="72" rx="8" fill="#0B1F17" stroke="#1E523D"/>
      <text x="470" y="151" class="mono" font-size="9.5" font-weight="700" letter-spacing="0.4" fill="#34D399">&#10003; LOCAL REPRODUCER &#183; ZERO DOCKER OVERHEAD</text>
      <text x="470" y="172" class="mono" font-size="11" font-weight="700" fill="#ECFDF5">go test -v ./internal/runner -run ^TestParse$</text>
      <text x="470" y="192" class="mono" font-size="9.5" fill="#6EE7B7">copied &#183; Go, Pytest, Vitest, Cargo, Ruff, Mypy</text>
    </g>

    <!-- Bottom Telemetry Status Strip -->
    <g class="step-4">
      <rect x="457.5" y="218.5" width="184" height="28" rx="6" fill="#131823" stroke="#242C3D"/>
      <circle cx="470" cy="232.5" r="3" fill="#38BDF8"/>
      <text x="480" y="236" class="mono" font-size="10" font-weight="600" fill="#CBD5E1">MCP Registry &#183; Active</text>

      <rect x="650.5" y="218.5" width="152" height="28" rx="6" fill="#131823" stroke="#242C3D"/>
      <text x="662" y="236" class="mono" font-size="10" font-weight="600" fill="#F59E0B">12 OS/Arch &#183; ready</text>
      <rect class="cur-blink" x="778" y="226" width="6" height="12" rx="1" fill="#F59E0B"/>
    </g>
  </g>
</svg>
"""


def build_pill(
    t: dict[str, str],
    uid: str,
    width: int,
    label: str,
    icon_svg: str,
    accent_color: str,
    badge_bg: str,
    badge_border: str,
    trailing_arrow: bool = True,
) -> str:
    h = 36
    arrow = f' <tspan fill="{t["muted"]}" font-weight="500">&#8599;</tspan>' if trailing_arrow else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" viewBox="0 0 {width} {h}" fill="none" role="img" aria-label="{esc(label)}">
  <defs>
    {outer_shell_defs(t, uid)}
    <style>
      .ui {{ font-family: {UI_FONT}; }}
    </style>
  </defs>
  <rect x="0.5" y="2.5" width="{width - 1}" height="{h - 3}" rx="9" fill="{t['key_skirt']}"/>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{h - 3}" rx="9" fill="url(#{uid}-card)" stroke="{t['card_border']}"/>
  <line x1="12" y1="1" x2="{width - 12}" y2="1" stroke="url(#{uid}-shine)" stroke-width="1"/>
  <rect x="7.5" y="6.5" width="22" height="22" rx="6" fill="{badge_bg}" stroke="{badge_border}"/>
  <g transform="translate(11.5, 10.5)">
    {icon_svg}
  </g>
  <text x="38" y="21.5" class="ui" font-size="12" font-weight="600" fill="{t['text']}">{esc(label)}{arrow}</text>
</svg>
"""


def build_section_bar(t: dict[str, str], uid: str, title: str, right_note: str) -> str:
    w, h = 846, 36
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{esc(title)}">
  <style>
    .ui {{ font-family: {UI_FONT}; }}
    .mono {{ font-family: {MONO_FONT}; }}
  </style>
  <rect x="2" y="11" width="8" height="14" rx="2.5" fill="{t['amber']}"/>
  <text x="18" y="23" class="ui" font-size="15" font-weight="700" letter-spacing="-0.2" fill="{t['text']}">{esc(title)}</text>
  <line x1="258" y1="18.5" x2="626" y2="18.5" stroke="{t['divider']}" stroke-dasharray="3 3"/>
  <text x="842" y="22" text-anchor="end" class="mono" font-size="11" font-weight="500" fill="{t['muted']}">{esc(right_note)} &#8599;</text>
</svg>
"""


def project_card_frame(
    t: dict[str, str],
    uid: str,
    title: str,
    tag: str,
    tag_color: str,
    tag_bg: str,
    tag_border: str,
    line1: str,
    line2: str,
    icon_inner: str,
    stage_inner: str,
) -> str:
    w, h = 414, 224
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="{esc(title)}">
  <defs>
    {outer_shell_defs(t, uid)}
    <style>
      .ui {{ font-family: {UI_FONT}; }}
      .mono {{ font-family: {MONO_FONT}; }}
      @keyframes flowDash {{
        to {{ stroke-dashoffset: -16; }}
      }}
      @keyframes softPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      .dash-flow {{ animation: flowDash 1.8s linear infinite; }}
      .pulse-node {{ animation: softPulse 3.2s ease-in-out infinite; }}
      @media (prefers-reduced-motion: reduce) {{
        .dash-flow, .pulse-node {{ animation: none !important; }}
      }}
    </style>
  </defs>

  <!-- Bevelled Outer Card -->
  <rect x="0.5" y="2.5" width="{w - 1}" height="{h - 3}" rx="13" fill="{t['key_skirt']}"/>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 3}" rx="13" fill="url(#{uid}-card)" stroke="{t['card_border']}"/>
  <line x1="20" y1="1" x2="{w - 20}" y2="1" stroke="url(#{uid}-shine)" stroke-width="1"/>

  <!-- Card Header -->
  <rect x="16.5" y="16.5" width="28" height="28" rx="7" fill="{tag_bg}" stroke="{tag_border}"/>
  <g transform="translate(22.5, 22.5)">
    {icon_inner}
  </g>
  <text x="53" y="35.5" class="ui" font-size="15" font-weight="700" letter-spacing="-0.2" fill="{t['text']}">{esc(title)}</text>

  <!-- Stack Tag Pill -->
  <rect x="{w - 130}.5" y="19.5" width="114" height="22" rx="11" fill="{tag_bg}" stroke="{tag_border}"/>
  <text x="{w - 73}" y="34" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="{tag_color}">{esc(tag)}</text>

  <!-- 2-Line Crisp Description -->
  <text x="17" y="66" class="ui" font-size="12" fill="{t['sub']}">{esc(line1)}</text>
  <text x="17" y="84" class="ui" font-size="12" fill="{t['sub']}">{esc(line2)}</text>

  <!-- Recessed Architecture / Product UI Stage -->
  <rect x="14.5" y="100.5" width="385" height="107" rx="9" fill="{t['well']}" stroke="{t['well_border']}"/>
  {stage_inner}
</svg>
"""


def build_project_cards(t: dict[str, str]) -> dict[str, str]:
    cards: dict[str, str] = {}

    # 1. gh-repro: Animated CI Failure -> Extractor -> Local Reproducer Pipeline
    icon_1 = f'<path d="M2 3.5L6.5 8L2 12.5M8.5 13H14" stroke="{t["sky"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    stage_1 = f"""
  <!-- Node 1: Failing Log -->
  <rect x="25.5" y="113.5" width="104" height="54" rx="7" fill="{t['card']}" stroke="{t['coral_border']}"/>
  <circle cx="37" cy="128" r="3" fill="{t['coral']}"/>
  <text x="45" y="131.5" class="mono" font-size="9.5" font-weight="700" fill="{t['coral']}">Actions Run</text>
  <text x="34" y="148" class="mono" font-size="10" font-weight="600" fill="{t['text']}">job #474773</text>
  <text x="34" y="160" class="mono" font-size="9" fill="{t['muted']}">exit code 1</text>

  <!-- Animated Connector 1 -->
  <line class="dash-flow" x1="130" y1="140" x2="154" y2="140" stroke="{t['amber']}" stroke-width="1.6" stroke-dasharray="4 4"/>
  <path d="M150 136.5L154.5 140L150 143.5" stroke="{t['amber']}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Node 2: Multi-Toolchain Parser -->
  <rect x="155.5" y="113.5" width="104" height="54" rx="7" fill="{t['card']}" stroke="{t['amber_border']}"/>
  <circle cx="167" cy="128" r="3" fill="{t['amber']}"/>
  <text x="175" y="131.5" class="mono" font-size="9.5" font-weight="700" fill="{t['amber']}">Log Parser</text>
  <text x="164" y="148" class="mono" font-size="10" font-weight="600" fill="{t['text']}">8 Toolchains</text>
  <text x="164" y="160" class="mono" font-size="9" fill="{t['muted']}">Go&#183;Py&#183;TS&#183;Rust</text>

  <!-- Animated Connector 2 -->
  <line class="dash-flow" x1="260" y1="140" x2="284" y2="140" stroke="{t['emerald']}" stroke-width="1.6" stroke-dasharray="4 4"/>
  <path d="M280 136.5L284.5 140L280 143.5" stroke="{t['emerald']}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Node 3: 1-Line Reproducer -->
  <rect x="285.5" y="113.5" width="103" height="54" rx="7" fill="{t['emerald_bg']}" stroke="{t['emerald_border']}"/>
  <circle class="pulse-node" cx="297" cy="128" r="3" fill="{t['emerald']}"/>
  <text x="305" y="131.5" class="mono" font-size="9.5" font-weight="700" fill="{t['emerald_text']}">Local Repro</text>
  <text x="294" y="148" class="mono" font-size="10" font-weight="700" fill="{t['text']}">go test -run</text>
  <text x="294" y="160" class="mono" font-size="9" fill="{t['emerald_text']}">0 Docker &#183; MCP</text>

  <!-- Stage Footer -->
  <text x="26" y="193" class="mono" font-size="9.5" font-weight="600" fill="{t['sub']}">Official MCP Registry &#183; io.github.dev-shiki/gh-repro</text>
  <text x="388" y="193" text-anchor="end" class="mono" font-size="9.5" font-weight="700" fill="{t['emerald_text']}">v0.2.0 &#8599;</text>
    """
    cards["project-1"] = project_card_frame(
        t,
        "p1",
        "gh-repro",
        "Go · CLI + MCP",
        t["sky"],
        t["sky_bg"],
        t["sky_border"],
        "Extracts failing GitHub Actions logs into a deterministic 1-line",
        "local test or lint command across Go, Python, TS, and Rust.",
        icon_1,
        stage_1,
    )

    # 2. devops-portfolio-platform: GitOps Pod Topology + Live Grafana p99 Sparkline
    icon_2 = f'<path d="M8 1.5L14 5V11L8 14.5L2 11V5L8 1.5Z" stroke="{t["emerald"]}" stroke-width="1.7" stroke-linejoin="round"/><circle cx="8" cy="8" r="2" fill="{t["emerald"]}"/>'
    stage_2 = f"""
  <!-- Left: ArgoCD GitOps Topology -->
  <rect x="25.5" y="114.5" width="76" height="44" rx="7" fill="{t['emerald_bg']}" stroke="{t['emerald_border']}"/>
  <text x="63.5" y="133" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" fill="{t['emerald_text']}">Argo CD</text>
  <text x="63.5" y="148" text-anchor="middle" class="mono" font-size="9" fill="{t['text']}">&#10003; Synced</text>

  <!-- Branch Lines -->
  <path d="M102 136.5H116M116 121.5V151.5M116 121.5H128M116 136.5H128M116 151.5H128" stroke="{t['emerald']}" stroke-width="1.2"/>

  <!-- 3 Kubernetes Pods -->
  <rect x="128.5" y="113.5" width="76" height="16" rx="4" fill="{t['card']}" stroke="{t['card_border']}"/>
  <circle cx="136.5" cy="121.5" r="2.2" fill="{t['emerald']}"/>
  <text x="143" y="124.5" class="mono" font-size="8.8" font-weight="600" fill="{t['text']}">api-pod-01</text>

  <rect x="128.5" y="132.5" width="76" height="16" rx="4" fill="{t['card']}" stroke="{t['card_border']}"/>
  <circle cx="136.5" cy="140.5" r="2.2" fill="{t['emerald']}"/>
  <text x="143" y="143.5" class="mono" font-size="8.8" font-weight="600" fill="{t['text']}">worker-02</text>

  <rect x="128.5" y="151.5" width="76" height="16" rx="4" fill="{t['card']}" stroke="{t['card_border']}"/>
  <circle cx="136.5" cy="159.5" r="2.2" fill="{t['sky']}"/>
  <text x="143" y="162.5" class="mono" font-size="8.8" font-weight="600" fill="{t['text']}">otel-trace</text>

  <!-- Right: Mini Grafana Telemetry Sparkline Card -->
  <linearGradient id="p2-area" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="{t['sky']}" stop-opacity="0.32"/>
    <stop offset="100%" stop-color="{t['sky']}" stop-opacity="0.0"/>
  </linearGradient>
  <rect x="216.5" y="113.5" width="172" height="56" rx="7" fill="{t['card']}" stroke="{t['card_border']}"/>
  <text x="226" y="128" class="mono" font-size="9" font-weight="700" fill="{t['muted']}">PROMETHEUS p99</text>
  <text x="378" y="128" text-anchor="end" class="mono" font-size="9.5" font-weight="700" fill="{t['sky']}">14.2 ms</text>
  <path d="M226 158 C244 156, 255 142, 272 146 C289 150, 302 135, 320 139 C338 143, 352 132, 376 135 L376 163 L226 163 Z" fill="url(#p2-area)"/>
  <path d="M226 158 C244 156, 255 142, 272 146 C289 150, 302 135, 320 139 C338 143, 352 132, 376 135" stroke="{t['sky']}" stroke-width="1.7" stroke-linecap="round"/>
  <circle class="pulse-node" cx="376" cy="135" r="3" fill="{t['sky']}"/>

  <text x="26" y="193" class="mono" font-size="9.5" font-weight="600" fill="{t['sub']}">Prometheus &#183; Grafana &#183; Loki &#183; Jaeger Tracing</text>
  <text x="388" y="193" text-anchor="end" class="mono" font-size="9.5" font-weight="700" fill="{t['emerald_text']}">GitOps &#8599;</text>
    """
    cards["project-2"] = project_card_frame(
        t,
        "p2",
        "devops-portfolio-platform",
        "K8s · Argo CD",
        t["emerald_text"],
        t["emerald_bg"],
        t["emerald_border"],
        "Cloud-native Kubernetes platform reconciled via Argo CD with",
        "Prometheus, Grafana, Loki, and Jaeger observability.",
        icon_2,
        stage_2,
    )

    # 3. solana-capital-guard-mcp: SPL Token-2022 Bytecode Extension Guard UI
    icon_3 = f'<path d="M8 1.5L13.5 3.8V8.2C13.5 11.4 11.1 13.8 8 14.8C4.9 13.8 2.5 11.4 2.5 8.2V3.8L8 1.5Z" stroke="{t["amber"]}" stroke-width="1.7" stroke-linejoin="round"/><path d="M5.8 8.1L7.3 9.6L10.4 6.5" stroke="{t["amber"]}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
    stage_3 = f"""
  <text x="26" y="121" class="mono" font-size="9.5" font-weight="700" fill="{t['muted']}">SPL-2022 MINT AUDIT &#183; TokenzQd...PxuEb</text>
  <rect x="310.5" y="109.5" width="78" height="17" rx="5" fill="{t['coral_bg']}" stroke="{t['coral_border']}"/>
  <text x="349.5" y="121" text-anchor="middle" class="mono" font-size="9" font-weight="700" fill="{t['coral']}">RISK: HIGH</text>

  <!-- 3 Extension Inspection Chips -->
  <rect x="25.5" y="131.5" width="114" height="44" rx="7" fill="{t['amber_bg']}" stroke="{t['amber_border']}"/>
  <text x="35" y="148" class="mono" font-size="9.5" font-weight="700" fill="{t['amber']}">TransferHook</text>
  <text x="35" y="164" class="mono" font-size="9.5" font-weight="600" fill="{t['text']}">&#9888; Custom CPI</text>

  <rect x="147.5" y="131.5" width="118" height="44" rx="7" fill="{t['coral_bg']}" stroke="{t['coral_border']}"/>
  <text x="157" y="148" class="mono" font-size="9.5" font-weight="700" fill="{t['coral']}">PermDelegate</text>
  <text x="157" y="164" class="mono" font-size="9.5" font-weight="600" fill="{t['text']}">&#10005; Drain Authority</text>

  <rect x="273.5" y="131.5" width="114" height="44" rx="7" fill="{t['emerald_bg']}" stroke="{t['emerald_border']}"/>
  <text x="283" y="148" class="mono" font-size="9.5" font-weight="700" fill="{t['emerald_text']}">FreezeAuth</text>
  <text x="283" y="164" class="mono" font-size="9.5" font-weight="600" fill="{t['text']}">&#10003; Revoked (0x0)</text>

  <text x="26" y="195" class="mono" font-size="9.5" font-weight="600" fill="{t['sub']}">Pre-trade vault policy engine for Solana MCP agents</text>
  <text x="388" y="195" text-anchor="end" class="mono" font-size="9.5" font-weight="700" fill="{t['amber']}">Inspect &#8599;</text>
    """
    cards["project-3"] = project_card_frame(
        t,
        "p3",
        "solana-capital-guard-mcp",
        "TS · SPL-2022",
        t["amber"],
        t["amber_bg"],
        t["amber_border"],
        "Pre-trade Solana Token-2022 mint inspector flagging hidden",
        "transfer hooks, permanent delegates, and freeze authorities.",
        icon_3,
        stage_3,
    )

    # 4. manifest-lab: Capability Sandbox & Conformance Matrix
    icon_4 = f'<rect x="2" y="2.5" width="12" height="11" rx="2.5" stroke="{t["sky"]}" stroke-width="1.7"/><line x1="2" y1="6" x2="14" y2="6" stroke="{t["sky"]}" stroke-width="1.4"/><circle cx="5" cy="9.8" r="1.2" fill="{t["emerald"]}"/>'
    stage_4 = f"""
  <!-- Left Mini Manifest JSON Box -->
  <rect x="25.5" y="112.5" width="186" height="64" rx="7" fill="{t['card']}" stroke="{t['card_border']}"/>
  <text x="35" y="127" class="mono" font-size="9" font-weight="700" fill="{t['muted']}">agent-manifest.json</text>
  <text x="35" y="143" class="mono" font-size="9.5" fill="{t['text']}">&quot;net:fetch&quot;: <tspan fill="{t['emerald_text']}">&quot;origin&quot;</tspan>,</text>
  <text x="35" y="156" class="mono" font-size="9.5" fill="{t['text']}">&quot;dom:read&quot;:  <tspan fill="{t['sky']}">&quot;scoped&quot;</tspan>,</text>
  <text x="35" y="169" class="mono" font-size="9.5" fill="{t['text']}">&quot;fs:write&quot;:  <tspan fill="{t['coral']}">&quot;deny&quot;</tspan></text>

  <!-- Right Conformance Scope Verdicts -->
  <rect x="222.5" y="112.5" width="165" height="19" rx="5" fill="{t['emerald_bg']}" stroke="{t['emerald_border']}"/>
  <text x="231" y="125" class="mono" font-size="9" font-weight="700" fill="{t['emerald_text']}">&#10003; ALLOW</text>
  <text x="379" y="125" text-anchor="end" class="mono" font-size="9" fill="{t['text']}">same-origin</text>

  <rect x="222.5" y="135" width="165" height="19" rx="5" fill="{t['sky_bg']}" stroke="{t['sky_border']}"/>
  <text x="231" y="147.5" class="mono" font-size="9" font-weight="700" fill="{t['sky']}">&#9679; SCOPED</text>
  <text x="379" y="147.5" text-anchor="end" class="mono" font-size="9" fill="{t['text']}">peer-sandbox</text>

  <rect x="222.5" y="157.5" width="165" height="19" rx="5" fill="{t['coral_bg']}" stroke="{t['coral_border']}"/>
  <text x="231" y="170" class="mono" font-size="9" font-weight="700" fill="{t['coral']}">&#10005; BLOCKED</text>
  <text x="379" y="170" text-anchor="end" class="mono" font-size="9" fill="{t['text']}">host-fs</text>

  <text x="26" y="195" class="mono" font-size="9.5" font-weight="600" fill="{t['sub']}">Open Agentic Web MVP 0.2 runtime &amp; boundary auditor</text>
  <text x="388" y="195" text-anchor="end" class="mono" font-size="9.5" font-weight="700" fill="{t['sky']}">Audit &#8599;</text>
    """
    cards["project-4"] = project_card_frame(
        t,
        "p4",
        "manifest-lab",
        "TS · Web Runtime",
        t["sky"],
        t["sky_bg"],
        t["sky_border"],
        "Browser sandbox and conformance checker for verifying agentic",
        "web manifests, capability scopes, and peer permission bounds.",
        icon_4,
        stage_4,
    )

    return cards


def build_stack_tray(t: dict[str, str], tech_icons: list[dict[str, str]]) -> str:
    w, h = 846, 164
    is_dark = t["mode"] == "dark"
    label_override = {
        "GitHub Actions": "GH Actions",
    }

    keycaps_svg: list[str] = []
    start_x = 25
    pitch = 80
    for idx, item in enumerate(tech_icons):
        kx = start_x + idx * pitch
        label = label_override.get(item["label"], item["label"])
        brand_color = item["dark_theme_fill"] if is_dark else item["light_theme_fill"]
        tint_op = "0.14" if is_dark else "0.10"
        keycaps_svg.append(
            f"""
  <g transform="translate({kx}, 54)">
    <!-- 3D Mechanical Keycap Skirt -->
    <rect x="0.5" y="4.5" width="75" height="86" rx="11" fill="{t['key_skirt']}"/>
    <!-- Raised Keycap Top -->
    <rect x="0.5" y="0.5" width="75" height="82" rx="11" fill="url(#stack-key)" stroke="{t['key_border']}"/>
    <line x1="12" y1="1.5" x2="64" y2="1.5" stroke="{t['shine']}" stroke-opacity="{0.14 if is_dark else 0.9}" stroke-width="1"/>
    <!-- Tinted Brand Well -->
    <rect x="19" y="12" width="38" height="38" rx="9" fill="{brand_color}" fill-opacity="{tint_op}"/>
    <svg x="26" y="19" width="24" height="24" viewBox="{item['viewBox']}">
      <path d="{item['path_d']}" fill="{brand_color}"/>
    </svg>
    <text x="38" y="68" text-anchor="middle" class="ui" font-size="10.5" font-weight="600" fill="{t['text']}">{esc(label)}</text>
  </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Tech Stack and Infrastructure">
  <defs>
    {outer_shell_defs(t, 'stack')}
    <linearGradient id="stack-key" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['key_top']}"/>
      <stop offset="100%" stop-color="{t['key_top_end']}"/>
    </linearGradient>
    <style>
      .ui {{ font-family: {UI_FONT}; }}
      .mono {{ font-family: {MONO_FONT}; }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="url(#stack-bg)" stroke="{t['border']}"/>
  <line x1="28" y1="1" x2="{w - 28}" y2="1" stroke="url(#stack-shine)" stroke-width="1"/>

  <rect x="25" y="20" width="8" height="14" rx="2.5" fill="{t['sky']}"/>
  <text x="41" y="31.5" class="ui" font-size="14.5" font-weight="700" letter-spacing="-0.2" fill="{t['text']}">Stack &amp; Daily Drivers</text>
  <text x="821" y="31.5" text-anchor="end" class="mono" font-size="11" fill="{t['muted']}">Languages &#183; Kubernetes &#183; GitOps &#183; Observability &#183; Cloud</text>

  {''.join(keycaps_svg)}
</svg>
"""


def monotone_cubic_path(pts: list[tuple[float, float]]) -> str:
    """Fritsch-Carlson monotone cubic Hermite spline -> SVG path 'M ... C ...' with zero overshoot."""
    n = len(pts)
    if n < 2:
        return ""
    dx = [pts[i + 1][0] - pts[i][0] for i in range(n - 1)]
    dy = [pts[i + 1][1] - pts[i][1] for i in range(n - 1)]
    slopes = [dy[i] / dx[i] if dx[i] != 0 else 0.0 for i in range(n - 1)]

    tangents = [0.0] * n
    tangents[0] = slopes[0]
    tangents[-1] = slopes[-1]
    for i in range(1, n - 1):
        if slopes[i - 1] * slopes[i] <= 0:
            tangents[i] = 0.0
        else:
            tangents[i] = (slopes[i - 1] + slopes[i]) * 0.5

    for i in range(n - 1):
        if slopes[i] == 0:
            tangents[i] = 0.0
            tangents[i + 1] = 0.0
        else:
            a = tangents[i] / slopes[i]
            b = tangents[i + 1] / slopes[i]
            sq = a * a + b * b
            if sq > 9.0:
                tau = 3.0 / (sq ** 0.5)
                tangents[i] = tau * a * slopes[i]
                tangents[i + 1] = tau * b * slopes[i]

    cmds = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(n - 1):
        h = dx[i] / 3.0
        x1 = pts[i][0] + h
        y1 = pts[i][1] + tangents[i] * h
        x2 = pts[i + 1][0] - h
        y2 = pts[i + 1][1] - tangents[i + 1] * h
        cmds.append(f"C {x1:.1f} {y1:.1f}, {x2:.1f} {y2:.1f}, {pts[i + 1][0]:.1f} {pts[i + 1][1]:.1f}")
    return " ".join(cmds)


def build_activity_heatmap(t: dict[str, str], contrib_raw: dict) -> str:
    w, h = 846, 244
    cal = contrib_raw["data"]["viewer"]["contributionsCollection"]["contributionCalendar"]
    total = cal["totalContributions"]
    weeks = cal["weeks"]

    active_days = sum(
        1 for wk in weeks for d in wk["contributionDays"] if d["contributionCount"] > 0
    )
    weekly_totals = [sum(int(d["contributionCount"]) for d in wk["contributionDays"]) for wk in weeks]
    n_weeks = len(weekly_totals)
    peak_wk = max(weekly_totals) if weekly_totals else 1
    avg_wk = round(sum(weekly_totals) / max(n_weeks, 1))
    y_max_val = 120.0

    chart_x0 = 56.0
    chart_x1 = 816.0
    chart_y_top = 50.0
    chart_y_bot = 146.0
    chart_h = chart_y_bot - chart_y_top
    step_x = (chart_x1 - chart_x0) / max(n_weeks - 1, 1)

    pts: list[tuple[float, float]] = []
    bars_svg: list[str] = []
    peaks_svg: list[str] = []
    month_labels_svg: list[str] = []
    last_month = None
    last_month_col = -99

    for col_idx, wk in enumerate(weeks):
        val = weekly_totals[col_idx]
        px = chart_x0 + col_idx * step_x
        clamped = min(float(val), y_max_val)
        py = chart_y_bot - (clamped / y_max_val) * chart_h
        pts.append((px, py))

        # Subtle baseline density bar per week
        if val > 0:
            bh = max(3.0, (clamped / y_max_val) * 24.0)
            bars_svg.append(
                f'<rect x="{px - 2.2:.1f}" y="{chart_y_bot - bh:.1f}" width="4.4" height="{bh:.1f}" rx="1.5" fill="{t["emerald"]}" fill-opacity="0.18"/>'
            )

        # Sprint peak markers
        if col_idx == n_weeks - 1:
            peaks_svg.append(
                f'<circle class="hm-halo" cx="{px:.1f}" cy="{py:.1f}" r="7.5" fill="{t["emerald"]}"/>'
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.6" fill="{t["emerald"]}" stroke="{t["bg"]}" stroke-width="1.5"/>'
            )
        elif val >= 70:
            peaks_svg.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.6" fill="{t["bg"]}" stroke="{t["emerald"]}" stroke-width="1.6"/>'
            )

        # Accurate month label using the majority-month day of each week (mid-week / last day)
        days = wk["contributionDays"]
        if days:
            anchor_day = days[min(3, len(days) - 1)]
            m_name = dt.date.fromisoformat(anchor_day["date"]).strftime("%b")
            if m_name != last_month:
                if col_idx - last_month_col >= 3:
                    month_labels_svg.append(
                        f'<text x="{px:.1f}" y="{chart_y_bot + 16}" text-anchor="middle" class="mono" font-size="9.5" fill="{t["muted"]}">{m_name}</text>'
                    )
                    last_month_col = col_idx
                last_month = m_name

    curve_d = monotone_cubic_path(pts)
    area_d = f"{curve_d} L {chart_x1:.1f} {chart_y_bot:.1f} L {chart_x0:.1f} {chart_y_bot:.1f} Z"

    grid_lines_svg = ""
    for gv in (0, 40, 80, 120):
        gy = chart_y_bot - (gv / y_max_val) * chart_h
        dash = "" if gv == 0 else ' stroke-dasharray="3 4"'
        grid_lines_svg += (
            f'<line x1="{chart_x0}" y1="{gy:.1f}" x2="{chart_x1}" y2="{gy:.1f}" stroke="{t["divider"]}"{dash}/>'
            f'<text x="{chart_x0 - 10}" y="{gy + 3.5:.1f}" text-anchor="end" class="mono" font-size="9.5" fill="{t["muted"]}">{gv}</text>'
        )

    floored_total = (total // 10) * 10

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="53-Week Contribution Velocity ({floored_total}+ contributions) and credentials">
  <defs>
    {outer_shell_defs(t, 'act')}
    <linearGradient id="vel-area" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['emerald']}" stop-opacity="{0.30 if t['mode'] == 'dark' else 0.22}"/>
      <stop offset="65%" stop-color="{t['sky']}" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="{t['emerald']}" stop-opacity="0.0"/>
    </linearGradient>
    <linearGradient id="vel-line" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['sky']}"/>
      <stop offset="45%" stop-color="{t['emerald']}"/>
      <stop offset="100%" stop-color="{t['emerald_text']}"/>
    </linearGradient>
    <style>
      .ui {{ font-family: {UI_FONT}; }}
      .mono {{ font-family: {MONO_FONT}; }}
      @keyframes liveHalo {{
        0%, 100% {{ opacity: 0.34; }}
        50% {{ opacity: 0.08; }}
      }}
      .hm-halo {{ animation: liveHalo 3.2s ease-in-out infinite; }}
      @media (prefers-reduced-motion: reduce) {{
        .hm-halo {{ animation: none !important; }}
      }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="url(#act-bg)" stroke="{t['border']}"/>
  <line x1="28" y1="1" x2="{w - 28}" y2="1" stroke="url(#act-shine)" stroke-width="1"/>

  <!-- Header -->
  <rect x="25" y="18" width="8" height="14" rx="2.5" fill="{t['emerald']}"/>
  <text x="41" y="29.5" class="ui" font-size="14.5" font-weight="700" letter-spacing="-0.2" fill="{t['text']}">53-Week Contribution Velocity</text>
  <text x="266" y="29.5" class="mono" font-size="11" font-weight="600" fill="{t['emerald_text']}">&#183; {floored_total:,}+ contributions &#183; {active_days} active days</text>

  <!-- Right Telemetry Summary Pills -->
  <rect x="615.5" y="14.5" width="96" height="22" rx="11" fill="{t['card']}" stroke="{t['card_border']}"/>
  <text x="663.5" y="29" text-anchor="middle" class="mono" font-size="9.5" font-weight="600" fill="{t['sub']}">Avg {avg_wk} / wk</text>

  <rect x="719.5" y="14.5" width="101" height="22" rx="11" fill="{t['emerald_bg']}" stroke="{t['emerald_border']}"/>
  <text x="770" y="29" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" fill="{t['emerald_text']}">Peak {peak_wk} / wk</text>

  <!-- Velocity Area Curve + Micro-Bars -->
  {grid_lines_svg}
  {''.join(bars_svg)}
  <path d="{area_d}" fill="url(#vel-area)"/>
  <path d="{curve_d}" stroke="url(#vel-line)" stroke-width="2" stroke-linecap="round"/>
  {''.join(peaks_svg)}
  {''.join(month_labels_svg)}

  <!-- Divider -->
  <line x1="25" y1="175.5" x2="821" y2="175.5" stroke="{t['divider']}"/>

  <!-- Bottom Credential & Milestone Rail -->
  <!-- 1. UIN Syarif Hidayatullah Jakarta -->
  <g transform="translate(25, 188)">
    <rect x="0.5" y="0.5" width="302" height="40" rx="9" fill="url(#act-card)" stroke="{t['card_border']}"/>
    <rect x="8.5" y="8.5" width="24" height="24" rx="6" fill="{t['amber_bg']}" stroke="{t['amber_border']}"/>
    <path d="M20.5 14L27 17.2L20.5 20.4L14 17.2L20.5 14ZM16.2 19V22.8C16.2 23.8 18.1 24.8 20.5 24.8C22.9 24.8 24.8 23.8 24.8 22.8V19" stroke="{t['amber']}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>
    <text x="41" y="19" class="ui" font-size="11.5" font-weight="700" fill="{t['text']}">UIN Syarif Hidayatullah Jakarta</text>
    <text x="41" y="33" class="mono" font-size="10" fill="{t['sub']}">B.S. in Computer Science &#183; 2024</text>
  </g>

  <!-- 2. AWS Certified Cloud Practitioner -->
  <g transform="translate(339, 188)">
    <rect x="0.5" y="0.5" width="236" height="40" rx="9" fill="url(#act-card)" stroke="{t['card_border']}"/>
    <rect x="8.5" y="8.5" width="24" height="24" rx="6" fill="{t['sky_bg']}" stroke="{t['sky_border']}"/>
    <path d="M20.5 13.5L25.5 15.6V19.6C25.5 22.4 23.4 24.6 20.5 25.5C17.6 24.6 15.5 22.4 15.5 19.6V15.6L20.5 13.5Z" stroke="{t['sky']}" stroke-width="1.4" stroke-linejoin="round"/>
    <path d="M18.4 19.5L19.8 20.9L22.7 18" stroke="{t['sky']}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>
    <text x="41" y="19" class="ui" font-size="11.5" font-weight="700" fill="{t['text']}">AWS Certified</text>
    <text x="41" y="33" class="mono" font-size="10" fill="{t['sub']}">Cloud Practitioner (CCP)</text>
  </g>

  <!-- 3. Official MCP Registry -->
  <g transform="translate(587, 188)">
    <rect x="0.5" y="0.5" width="234" height="40" rx="9" fill="url(#act-card)" stroke="{t['card_border']}"/>
    <rect x="8.5" y="8.5" width="24" height="24" rx="6" fill="{t['emerald_bg']}" stroke="{t['emerald_border']}"/>
    <circle cx="20.5" cy="20.5" r="5.5" stroke="{t['emerald']}" stroke-width="1.5"/>
    <circle cx="20.5" cy="20.5" r="2" fill="{t['emerald']}"/>
    <text x="41" y="19" class="ui" font-size="11.5" font-weight="700" fill="{t['text']}">Official MCP Registry</text>
    <text x="41" y="33" class="mono" font-size="10" fill="{t['emerald_text']}">7 Active Servers Published</text>
  </g>
</svg>
"""


def validate_svg(name: str, content: str) -> None:
    try:
        ET.fromstring(content)
    except ET.ParseError as exc:
        raise SystemExit(f"[FATAL] XML parse error in {name}: {exc}") from exc

    forbidden = ["@import", "<foreignObject", "rgba(", "&nbsp;", "&middot;", "&rarr;", "&mdash;"]
    for token in forbidden:
        if token in content:
            raise SystemExit(f"[FATAL] Forbidden token {token!r} found in {name}")

    if re.search(r"https?://", content.replace("http://www.w3.org/2000/svg", "")):
        raise SystemExit(f"[FATAL] External URL found inside {name} (violates GitHub SVG CSP)")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    tech_icons = json.loads((DATA_DIR / "tech_icons.json").read_text(encoding="utf-8"))
    contact_icons = json.loads((DATA_DIR / "contact_icons.json").read_text(encoding="utf-8"))
    contrib_raw = json.loads((DATA_DIR / "contributions.json").read_text(encoding="utf-8"))

    written = 0
    for mode in ("dark", "light"):
        t = get_theme(mode)

        outputs: dict[str, str] = {}
        outputs[f"hero-{mode}.svg"] = build_hero(t)

        gmail_svg = f'<svg width="15" height="15" viewBox="0 0 24 24"><path d="{contact_icons["gmail"]["path_d"]}" fill="{t["coral"]}"/></svg>'
        linkedin_svg = f'<svg width="15" height="15" viewBox="0 0 24 24"><path d="{contact_icons["linkedin"]["path_d"]}" fill="{t["sky"]}"/></svg>'
        portfolio_svg = f'<svg width="15" height="15" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6.2" stroke="{t["amber"]}" stroke-width="1.5"/><path d="M2 8H14M8 2C9.8 3.9 9.8 12.1 8 14C6.2 12.1 6.2 3.9 8 2Z" stroke="{t["amber"]}" stroke-width="1.3"/></svg>'
        mcp_svg = f'<svg width="15" height="15" viewBox="0 0 16 16"><path d="M8 1.5L13.5 4.7V11.3L8 14.5L2.5 11.3V4.7L8 1.5Z" stroke="{t["emerald"]}" stroke-width="1.5" stroke-linejoin="round"/><circle cx="8" cy="8" r="2.2" fill="{t["emerald"]}"/></svg>'

        outputs[f"pill-email-{mode}.svg"] = build_pill(
            t, "pe", 242, "nandaleoardana@gmail.com", gmail_svg, t["coral"], t["coral_bg"], t["coral_border"], trailing_arrow=False
        )
        outputs[f"pill-linkedin-{mode}.svg"] = build_pill(
            t, "pl", 136, "LinkedIn", linkedin_svg, t["sky"], t["sky_bg"], t["sky_border"]
        )
        outputs[f"pill-portfolio-{mode}.svg"] = build_pill(
            t, "pp", 162, "Portfolio Hub", portfolio_svg, t["amber"], t["amber_bg"], t["amber_border"]
        )
        outputs[f"pill-mcp-{mode}.svg"] = build_pill(
            t, "pm", 224, "MCP Registry · 7 Live", mcp_svg, t["emerald"], t["emerald_bg"], t["emerald_border"]
        )

        outputs[f"section-projects-{mode}.svg"] = build_section_bar(
            t, "sp", "Featured Systems & Open Source", "Select a card to open repository"
        )

        for key, svg_str in build_project_cards(t).items():
            outputs[f"{key}-{mode}.svg"] = svg_str

        outputs[f"stack-{mode}.svg"] = build_stack_tray(t, tech_icons)
        outputs[f"activity-{mode}.svg"] = build_activity_heatmap(t, contrib_raw)

        for filename, content in outputs.items():
            validate_svg(filename, content)
            (ASSETS_DIR / filename).write_text(content, encoding="utf-8", newline="\n")
            written += 1

    print(f"Successfully generated and XML-validated {written} SVG assets in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
