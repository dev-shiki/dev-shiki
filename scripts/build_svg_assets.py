#!/usr/bin/env python3
"""
Generator for dev-shiki's frameless, transparent-background SVG pieces:
1. masthead-{dark,light}.svg  - Editorial typography + live 53x7 Nusantara Tenun commit loom
2. schematic-{1..4}-{dark,light}.svg - 1-ink orthographic CAD schematics for the 2x2 HTML table
3. stack-{dark,light}.svg     - Bare monochrome vector tooling strip (zero boxes/pills)

Design rules:
- 100% transparent SVG canvas (blends seamlessly into any GitHub theme & table zebra row)
- Neutral print ink + ONE focal pigment (Terracotta Vermilion #E06C47 / #C24E2B)
- Zero SaaS rounded cards, zero tinted icon boxes, zero 4-color status pills
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"

UI_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
MONO_FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"


def get_palette(mode: str) -> dict[str, str]:
    if mode == "dark":
        return {
            "mode": "dark",
            "ink": "#E6E2D8",
            "sub": "#9198A1",
            "muted": "#656D76",
            "rule": "#2A313C",
            "warp": "#1E242D",
            "icon": "#C9D1D9",
            "accent": "#E06C47",
            "accent_soft": "#E06C47",
        }
    return {
        "mode": "light",
        "ink": "#1F2328",
        "sub": "#4D555E",
        "muted": "#6E7781",
        "rule": "#D0D7DE",
        "warp": "#E6EAEF",
        "icon": "#24292F",
        "accent": "#C24E2B",
        "accent_soft": "#C24E2B",
    }


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fiducial_cross(x: float, y: float, color: str) -> str:
    return (
        f'<line x1="{x - 3.5}" y1="{y}" x2="{x + 3.5}" y2="{y}" stroke="{color}" stroke-width="1"/>'
        f'<line x1="{x}" y1="{y - 3.5}" x2="{x}" y2="{y + 3.5}" stroke="{color}" stroke-width="1"/>'
    )


def build_masthead(p: dict[str, str], contrib_raw: dict) -> str:
    w, h = 846, 194
    cal = contrib_raw["data"]["viewer"]["contributionsCollection"]["contributionCalendar"]
    total = cal["totalContributions"]
    weeks = cal["weeks"]

    loom_x0 = 436.0
    loom_y0 = 54.0
    dx = 7.25
    dy = 14.2
    loom_w = 52 * dx

    # Subtle horizontal warp threads for the 7 days of the week
    warp_lines = [
        f'<line x1="{loom_x0 - 4:.1f}" y1="{loom_y0 + r * dy:.1f}" x2="{loom_x0 + loom_w + 4:.1f}" y2="{loom_y0 + r * dy:.1f}" stroke="{p["warp"]}" stroke-width="0.6"/>'
        for r in range(7)
    ]

    stitches: list[str] = []
    for col_idx, wk in enumerate(weeks):
        cx = loom_x0 + col_idx * dx
        for d in wk["contributionDays"]:
            row_idx = int(d["weekday"])
            cnt = int(d["contributionCount"])
            cy = loom_y0 + row_idx * dy

            if cnt <= 0:
                stitches.append(
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="0.85" fill="{p["rule"]}"/>'
                )
            elif cnt <= 3:
                # Diagonal Parang thread
                stitches.append(
                    f'<line x1="{cx - 2.0:.1f}" y1="{cy + 2.5:.1f}" x2="{cx + 2.0:.1f}" y2="{cy - 2.5:.1f}" stroke="{p["muted"]}" stroke-width="1.05" stroke-linecap="round"/>'
                )
            elif cnt <= 11:
                # Woven geometric lozenge
                stitches.append(
                    f'<polygon points="{cx:.1f},{cy - 3.1:.1f} {cx + 2.5:.1f},{cy:.1f} {cx:.1f},{cy + 3.1:.1f} {cx - 2.5:.1f},{cy:.1f}" stroke="{p["ink"]}" stroke-width="1.0" fill="none"/>'
                )
            else:
                # High-output sprint knot: 4-point Nusantara Kawung star in Terracotta
                pulse_cls = ' class="knot-live"' if col_idx >= len(weeks) - 3 else ""
                stitches.append(
                    f'<path{pulse_cls} d="M{cx:.1f} {cy - 4.1:.1f} L{cx + 1.25:.1f} {cy - 1.25:.1f} L{cx + 4.1:.1f} {cy:.1f} L{cx + 1.25:.1f} {cy + 1.25:.1f} L{cx:.1f} {cy + 4.1:.1f} L{cx - 1.25:.1f} {cy + 1.25:.1f} L{cx - 4.1:.1f} {cy:.1f} L{cx - 1.25:.1f} {cy - 1.25:.1f} Z" fill="{p["accent"]}"/>'
                )

    floored_total = (total // 10) * 10

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Nanda Leo Ardana - Software Engineer">
  <style>
    .ui {{ font-family: {UI_FONT}; }}
    .mono {{ font-family: {MONO_FONT}; }}
    @keyframes sigDraw {{
      0% {{ stroke-dashoffset: 96; }}
      100% {{ stroke-dashoffset: 0; }}
    }}
    @keyframes knotBreath {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.55; }}
    }}
    .sig-line {{
      stroke-dasharray: 96;
      stroke-dashoffset: 0;
      animation: sigDraw 1.4s cubic-bezier(0.22, 1, 0.36, 1) 1;
    }}
    .knot-live {{
      animation: knotBreath 4.5s ease-in-out infinite;
    }}
    @media (prefers-reduced-motion: reduce) {{
      .sig-line, .knot-live {{ animation: none !important; }}
    }}
  </style>

  <!-- Architectural Print Rules & Corner Registration Crosshairs -->
  {fiducial_cross(10.5, 10.5, p['muted'])}
  {fiducial_cross(835.5, 10.5, p['muted'])}
  {fiducial_cross(10.5, 183.5, p['muted'])}
  {fiducial_cross(835.5, 183.5, p['muted'])}
  <line x1="22" y1="10.5" x2="824" y2="10.5" stroke="{p['rule']}" stroke-width="1"/>
  <line x1="22" y1="183.5" x2="824" y2="183.5" stroke="{p['rule']}" stroke-width="1"/>
  <line x1="412.5" y1="24" x2="412.5" y2="170" stroke="{p['rule']}" stroke-width="1"/>

  <!-- Left Plate: Nusantara Kawung Seal + Editorial Typography -->
  <g transform="translate(24, 32)">
    <!-- 4-lobe geometric Kawung seal -->
    <rect x="0.5" y="0.5" width="13" height="13" stroke="{p['accent']}" stroke-width="1.1"/>
    <path d="M7 1C8.8 3.6 8.8 6.4 7 7C5.2 6.4 5.2 3.6 7 1ZM7 13C8.8 10.4 8.8 7.6 7 7C5.2 7.6 5.2 10.4 7 13ZM1 7C3.6 5.2 6.4 5.2 7 7C6.4 8.8 3.6 8.8 1 7ZM13 7C10.4 5.2 7.6 5.2 7 7C7.6 8.8 10.4 8.8 13 7Z" stroke="{p['accent']}" stroke-width="0.9"/>
    <text x="22" y="10.5" class="mono" font-size="10" letter-spacing="0.6" fill="{p['muted']}">06&#176;10&#39;S  106&#176;38&#39;E  &#183;  TANGERANG, ID</text>
  </g>

  <text x="24" y="84" class="ui" font-size="31" font-weight="800" letter-spacing="-0.8" fill="{p['ink']}">Nanda Leo Ardana</text>

  <line class="sig-line" x1="24" y1="97.5" x2="116" y2="97.5" stroke="{p['accent']}" stroke-width="1.8" stroke-linecap="round"/>
  <text x="126" y="101" class="mono" font-size="10.5" fill="{p['muted']}">@dev-shiki  &#183;  UTC+7</text>

  <text x="24" y="128" class="ui" font-size="13.2" fill="{p['sub']}">Backend services, Go &amp; TypeScript CLI tooling,</text>
  <text x="24" y="147" class="ui" font-size="13.2" fill="{p['sub']}">stdio MCP servers, and Kubernetes infrastructure.</text>

  <text x="24" y="169" class="mono" font-size="10" fill="{p['muted']}">B.S. CS, UIN Jakarta &#39;24  &#183;  AWS Cloud Practitioner</text>

  <!-- Right Plate: Live 53x7 Tenun Commit Loom -->
  <text x="434" y="37" class="mono" font-size="9.5" letter-spacing="0.6" fill="{p['muted']}">53W &#215; 7D TENUN COMMIT WEAVE</text>
  <text x="820" y="37" text-anchor="end" class="mono" font-size="9.5" font-weight="600" fill="{p['accent']}">{floored_total:,}+ COMMITS</text>

  {''.join(warp_lines)}
  {''.join(stitches)}

  <text x="434" y="169" class="mono" font-size="9.5" fill="{p['muted']}">Dec &#39;25 &#8594; Dec &#39;26</text>
  <text x="820" y="169" text-anchor="end" class="mono" font-size="9.5" fill="{p['muted']}">&#183; 0   / 1-3   &#9671; 4-11   <tspan fill="{p['accent']}">&#10022;</tspan> 12+</text>
</svg>
"""


def build_schematics(p: dict[str, str]) -> dict[str, str]:
    w, h = 384, 62
    common_head = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" """
    style = f"""
  <style>
    .mono {{ font-family: {MONO_FONT}; }}
    @keyframes dashMove {{ to {{ stroke-dashoffset: -12; }} }}
    .flow {{ animation: dashMove 2.2s linear infinite; }}
    @media (prefers-reduced-motion: reduce) {{ .flow {{ animation: none !important; }} }}
  </style>"""

    out: dict[str, str] = {}

    # Schematic 1: gh-repro deterministic log -> AST/regex -> local test cmd
    out["schematic-1"] = (
        common_head
        + 'aria-label="gh-repro pipeline schematic">'
        + style
        + f"""
  <line x1="0" y1="6.5" x2="{w}" y2="6.5" stroke="{p['rule']}" stroke-width="0.75"/>
  <rect x="2.5" y="18.5" width="96" height="32" stroke="{p['rule']}" stroke-width="1"/>
  <text x="50.5" y="32" text-anchor="middle" class="mono" font-size="9.5" fill="{p['ink']}">failed run</text>
  <text x="50.5" y="44" text-anchor="middle" class="mono" font-size="8.5" fill="{p['muted']}">actions log</text>

  <line class="flow" x1="99" y1="34.5" x2="128" y2="34.5" stroke="{p['accent']}" stroke-width="1.2" stroke-dasharray="3 3"/>
  <path d="M124.5 31.5 L128.5 34.5 L124.5 37.5" stroke="{p['accent']}" stroke-width="1.1" fill="none"/>

  <rect x="130.5" y="18.5" width="110" height="32" stroke="{p['rule']}" stroke-width="1"/>
  <text x="185.5" y="32" text-anchor="middle" class="mono" font-size="9.5" fill="{p['ink']}">8 extractors</text>
  <text x="185.5" y="44" text-anchor="middle" class="mono" font-size="8.5" fill="{p['muted']}">go&#183;py&#183;ts&#183;rust</text>

  <line x1="241" y1="34.5" x2="269" y2="34.5" stroke="{p['ink']}" stroke-width="1"/>
  <path d="M265.5 31.5 L269.5 34.5 L265.5 37.5" stroke="{p['ink']}" stroke-width="1" fill="none"/>

  <rect x="271.5" y="18.5" width="110" height="32" stroke="{p['accent']}" stroke-width="1.1"/>
  <text x="326.5" y="32" text-anchor="middle" class="mono" font-size="9.5" font-weight="600" fill="{p['ink']}">go test -run</text>
  <text x="326.5" y="44" text-anchor="middle" class="mono" font-size="8.5" fill="{p['accent']}">0 docker &#183; mcp</text>
</svg>
"""
    )

    # Schematic 2: devops-portfolio-platform GitOps reconciliation + OTel collector topology
    out["schematic-2"] = (
        common_head
        + 'aria-label="GitOps and OpenTelemetry cluster topology">'
        + style
        + f"""
  <line x1="0" y1="6.5" x2="{w}" y2="6.5" stroke="{p['rule']}" stroke-width="0.75"/>
  <rect x="2.5" y="18.5" width="76" height="32" stroke="{p['rule']}" stroke-width="1"/>
  <text x="40.5" y="32" text-anchor="middle" class="mono" font-size="9.2" fill="{p['ink']}">argo-cd</text>
  <text x="40.5" y="44" text-anchor="middle" class="mono" font-size="8.2" fill="{p['accent']}">gitops sync</text>

  <path d="M79 34.5 H96 M96 22.5 V46.5 M96 22.5 H110 M96 34.5 H110 M96 46.5 H110" stroke="{p['muted']}" stroke-width="1"/>

  <rect x="110.5" y="16.5" width="108" height="36" stroke="{p['rule']}" stroke-width="1"/>
  <text x="164.5" y="31" text-anchor="middle" class="mono" font-size="9.2" fill="{p['ink']}">k8s workloads</text>
  <text x="164.5" y="44" text-anchor="middle" class="mono" font-size="8.2" fill="{p['muted']}">api &#183; worker &#183; ingress</text>

  <line class="flow" x1="219" y1="34.5" x2="251" y2="34.5" stroke="{p['accent']}" stroke-width="1.1" stroke-dasharray="3 3"/>
  <path d="M247.5 31.5 L251.5 34.5 L247.5 37.5" stroke="{p['accent']}" stroke-width="1.1" fill="none"/>

  <rect x="253.5" y="18.5" width="128" height="32" stroke="{p['ink']}" stroke-width="1"/>
  <text x="317.5" y="32" text-anchor="middle" class="mono" font-size="9.2" fill="{p['ink']}">otel telemetry</text>
  <text x="317.5" y="44" text-anchor="middle" class="mono" font-size="8.2" fill="{p['muted']}">prom &#183; loki &#183; jaeger</text>
</svg>
"""
    )

    # Schematic 3: solana-capital-guard-mcp actual SPL Token-2022 TLV Account Byte Layout
    out["schematic-3"] = (
        common_head
        + 'aria-label="SPL Token-2022 Mint TLV byte layout">'
        + style
        + f"""
  <defs>
    <pattern id="diag-hatch-{p['mode']}" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <line x1="0" y1="0" x2="0" y2="5" stroke="{p['accent']}" stroke-width="0.9" stroke-opacity="0.45"/>
    </pattern>
  </defs>
  <line x1="0" y1="6.5" x2="{w}" y2="6.5" stroke="{p['rule']}" stroke-width="0.75"/>

  <!-- Contiguous Mint Account Byte Buffer [0..82..165..TLV] -->
  <rect x="2.5" y="18.5" width="92" height="25" stroke="{p['rule']}" stroke-width="1"/>
  <text x="48.5" y="34" text-anchor="middle" class="mono" font-size="9" fill="{p['sub']}">Mint [82B]</text>

  <rect x="94.5" y="18.5" width="38" height="25" stroke="{p['rule']}" stroke-width="1"/>
  <text x="113.5" y="34" text-anchor="middle" class="mono" font-size="9" fill="{p['muted']}">0x02</text>

  <rect x="132.5" y="18.5" width="118" height="25" stroke="{p['ink']}" stroke-width="1"/>
  <text x="191.5" y="34" text-anchor="middle" class="mono" font-size="9" fill="{p['ink']}">TransferHook</text>

  <rect x="250.5" y="18.5" width="131" height="25" fill="url(#diag-hatch-{p['mode']})" stroke="{p['accent']}" stroke-width="1.1"/>
  <text x="316" y="34" text-anchor="middle" class="mono" font-size="9" font-weight="600" fill="{p['ink']}">PermDelegate</text>

  <!-- Byte Offset Ruler -->
  <text x="2.5" y="55" class="mono" font-size="8.2" fill="{p['muted']}">0x00</text>
  <text x="94.5" y="55" class="mono" font-size="8.2" fill="{p['muted']}">0x52</text>
  <text x="132.5" y="55" class="mono" font-size="8.2" fill="{p['muted']}">TLV[0]</text>
  <text x="381.5" y="55" text-anchor="end" class="mono" font-size="8.2" fill="{p['accent']}">TLV[n] &#183; guard</text>
</svg>
"""
    )

    # Schematic 4: manifest-lab Host <-> Peer Origin Isolation Boundary
    out["schematic-4"] = (
        common_head
        + 'aria-label="Agentic web capability isolation boundary">'
        + style
        + f"""
  <line x1="0" y1="6.5" x2="{w}" y2="6.5" stroke="{p['rule']}" stroke-width="0.75"/>

  <rect x="2.5" y="18.5" width="108" height="32" stroke="{p['rule']}" stroke-width="1"/>
  <text x="56.5" y="32" text-anchor="middle" class="mono" font-size="9.2" fill="{p['ink']}">host runtime</text>
  <text x="56.5" y="44" text-anchor="middle" class="mono" font-size="8.4" fill="{p['muted']}">manifest v0.2</text>

  <line x1="111" y1="28.5" x2="263" y2="28.5" stroke="{p['ink']}" stroke-width="1"/>
  <line x1="111" y1="41.5" x2="191" y2="41.5" stroke="{p['muted']}" stroke-width="1" stroke-dasharray="2 2"/>
  <text x="194" y="44.5" class="mono" font-size="9" font-weight="700" fill="{p['accent']}">&#215;</text>

  <!-- Sandbox Isolation Wall -->
  <line x1="191.5" y1="13" x2="191.5" y2="56" stroke="{p['accent']}" stroke-width="1.2" stroke-dasharray="3 2"/>
  <text x="187" y="23" text-anchor="end" class="mono" font-size="8" fill="{p['muted']}">rpc</text>
  <text x="200" y="54" class="mono" font-size="8" fill="{p['accent']}">origin wall</text>

  <rect x="265.5" y="18.5" width="116" height="32" stroke="{p['rule']}" stroke-width="1"/>
  <text x="323.5" y="32" text-anchor="middle" class="mono" font-size="9.2" fill="{p['ink']}">peer sandbox</text>
  <text x="323.5" y="44" text-anchor="middle" class="mono" font-size="8.4" fill="{p['muted']}">scoped capabilities</text>
</svg>
"""
    )

    return out


def build_stack_strip(p: dict[str, str], tech_icons: list[dict[str, str]]) -> str:
    w, h = 846, 68
    label_override = {
        "GitHub Actions": "Actions",
        "PostgreSQL": "Postgres",
    }

    items_svg: list[str] = []
    pitch = 82.0
    start_x = 18.0
    for idx, item in enumerate(tech_icons):
        cx = start_x + idx * pitch + 36.0
        lbl = label_override.get(item["label"], item["label"])
        items_svg.append(
            f"""
  <g transform="translate({cx - 10:.1f}, 14)">
    <svg x="0" y="0" width="20" height="20" viewBox="{item['viewBox']}">
      <path d="{item['path_d']}" fill="{p['icon']}"/>
    </svg>
    <text x="10" y="36" text-anchor="middle" class="mono" font-size="9.8" fill="{p['sub']}">{esc(lbl)}</text>
  </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img" aria-label="Core stack: Go, TypeScript, Python, Kubernetes, Docker, Argo CD, Prometheus, PostgreSQL, GitHub Actions, AWS">
  <style>
    .mono {{ font-family: {MONO_FONT}; }}
  </style>
  <line x1="0" y1="2.5" x2="{w}" y2="2.5" stroke="{p['rule']}" stroke-width="1"/>
  {''.join(items_svg)}
  <line x1="0" y1="65.5" x2="{w}" y2="65.5" stroke="{p['rule']}" stroke-width="1"/>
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
        raise SystemExit(f"[FATAL] External URL found inside {name}")


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old_svg in ASSETS_DIR.glob("*.svg"):
        old_svg.unlink()

    tech_icons = json.loads((DATA_DIR / "tech_icons.json").read_text(encoding="utf-8"))
    contrib_raw = json.loads((DATA_DIR / "contributions.json").read_text(encoding="utf-8"))

    written = 0
    for mode in ("dark", "light"):
        p = get_palette(mode)
        outputs: dict[str, str] = {
            f"masthead-{mode}.svg": build_masthead(p, contrib_raw),
            f"stack-{mode}.svg": build_stack_strip(p, tech_icons),
        }
        for key, svg_str in build_schematics(p).items():
            outputs[f"{key}-{mode}.svg"] = svg_str

        for filename, content in outputs.items():
            validate_svg(filename, content)
            (ASSETS_DIR / filename).write_text(content, encoding="utf-8", newline="\n")
            written += 1

    print(f"Generated and XML-validated {written} transparent SVG assets in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
