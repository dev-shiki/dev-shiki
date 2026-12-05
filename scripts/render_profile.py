#!/usr/bin/env python3
"""Compile live GitHub, MCP Registry, and Glama telemetry into profile SVGs.

100% Python 3.12 standard library. Zero third-party dependencies.
Implements per-collector Last-Known-Good (LKG) fallback and a semantic
SHA-256 state guard so scheduled runs never create noisy commits when
upstream metrics have not changed.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
TELEMETRY_PATH = ASSETS_DIR / "telemetry.json"

GITHUB_USER = "dev-shiki"
WIB = timezone(timedelta(hours=7))

SANS_STACK = (
    '-apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", '
    "Helvetica, Arial, sans-serif"
)
MONO_STACK = (
    'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, '
    '"Liberation Mono", monospace'
)

# Core non-fork systems, CLI, MCP, and cloud-native repositories (excludes slide decks).
SYSTEMS_REPOS: tuple[str, ...] = (
    "gh-repro",
    "devops-portfolio-platform",
    "manifest-lab",
    "solana-capital-guard-mcp",
    "cortensor-release-gate",
    "saringlocal",
    "ai-product-qa",
    "booklist-back",
)

# Priority ordering for the top 5 MCP servers shown in Card 02.
MCP_PRIORITY: tuple[str, ...] = (
    "gh-repro",
    "ai-agent-guardrail-mcp",
    "pkg-risk-radar",
    "outbound-domain-preflight",
    "docs-changelog-mcp",
)

# Exclude non-OSS practice orgs and non-code directory listings from upstream patch trace.
EXCLUDED_PR_ORGS: tuple[str, ...] = ("aegis-immortal2",)
DIRECTORY_LISTING_REPOS: frozenset[str] = frozenset(
    {
        "punkpeye/awesome-mcp-servers",
        "cortensor/community-projects",
    }
)

REPO_LANG_OVERRIDES: dict[str, str] = {
    "gnoverse/gno-mcp": "GO",
    "datazip-inc/olake-go": "GO",
    "limitlessprojects/Go-Hybrid": "RS",
    "bad-antics/lateralus-lang": "C99",
}

LANG_ABBREV: dict[str, str] = {
    "Go": "GO",
    "Rust": "RS",
    "C": "C99",
    "C++": "CPP",
    "TypeScript": "TS",
    "JavaScript": "JS",
    "Python": "PY",
    "Solidity": "SOL",
    "Shell": "SH",
}


@dataclass(frozen=True)
class PillPalette:
    fg: str
    bg: str
    border: str


@dataclass(frozen=True)
class Theme:
    name: str
    surface: str
    surface_elev: str
    cell_bg: str
    border: str
    divider: str
    grid: str
    reg_mark: str
    ink_primary: str
    ink_secondary: str
    ink_muted: str
    wire: str
    track_bg: str
    glow_color: str
    glow_opacity: str
    emerald: PillPalette
    cyan: PillPalette
    amber: PillPalette
    neutral: PillPalette


DARK_THEME = Theme(
    name="dark",
    surface="#10151C",
    surface_elev="#151C26",
    cell_bg="#131923",
    border="#263040",
    divider="#1E2736",
    grid="#1C2432",
    reg_mark="#334155",
    ink_primary="#E6EDF3",
    ink_secondary="#8B949E",
    ink_muted="#64748B",
    wire="#334155",
    track_bg="#1B2330",
    glow_color="#38BDF8",
    glow_opacity="0.09",
    emerald=PillPalette(fg="#10B981", bg="#062E24", border="#065F46"),
    cyan=PillPalette(fg="#38BDF8", bg="#0C2A3E", border="#0369A1"),
    amber=PillPalette(fg="#F59E0B", bg="#312107", border="#92400E"),
    neutral=PillPalette(fg="#C9D1D9", bg="#161D27", border="#303C4F"),
)

LIGHT_THEME = Theme(
    name="light",
    surface="#FFFFFF",
    surface_elev="#F8FAFC",
    cell_bg="#F8FAFC",
    border="#CBD5E1",
    divider="#E2E8F0",
    grid="#E2E8F0",
    reg_mark="#94A3B8",
    ink_primary="#0F172A",
    ink_secondary="#475569",
    ink_muted="#64748B",
    wire="#94A3B8",
    track_bg="#E2E8F0",
    glow_color="#0284C7",
    glow_opacity="0.07",
    emerald=PillPalette(fg="#059669", bg="#ECFDF5", border="#A7F3D0"),
    cyan=PillPalette(fg="#0284C7", bg="#E0F2FE", border="#BAE6FD"),
    amber=PillPalette(fg="#D97706", bg="#FEF3C7", border="#FDE68A"),
    neutral=PillPalette(fg="#334155", bg="#F1F5F9", border="#CBD5E1"),
)

THEMES: tuple[Theme, ...] = (DARK_THEME, LIGHT_THEME)


def esc(text: object) -> str:
    """XML-escape text content including quotes."""
    return xml_escape(str(text), {'"': "&quot;", "'": "&apos;"})


def truncate_chars(text: str, max_chars: int) -> str:
    """Deterministically clamp string length with ASCII-clean ellipsis."""
    if len(text) <= max_chars:
        return text
    if max_chars <= 3:
        return text[:max_chars]
    return text[: max_chars - 3].rstrip() + "..."


def http_get_text(url: str, *, github_token: str | None = None, timeout: int = 15) -> str:
    """Fetch UTF-8 response body with bounded timeout and single transient retry."""
    headers = {
        "User-Agent": "dev-shiki-profile-telemetry/1.0 (+https://github.com/dev-shiki)",
    }
    if github_token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {github_token}"
        headers["Accept"] = "application/vnd.github+json"
        headers["X-GitHub-Api-Version"] = "2022-11-28"

    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_exc = exc
            if attempt == 0:
                time.sleep(0.8)
    assert last_exc is not None
    raise last_exc


def http_get_json(url: str, *, github_token: str | None = None) -> dict | list:
    return json.loads(http_get_text(url, github_token=github_token))


def load_previous_telemetry() -> dict:
    if not TELEMETRY_PATH.exists():
        return {}
    try:
        return json.loads(TELEMETRY_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


# ---------------------------------------------------------------------------
# Live Telemetry Collectors (with per-section Last-Known-Good fallback)
# ---------------------------------------------------------------------------


def collect_mcp_registry(prev: dict, status_map: dict[str, str]) -> dict:
    fallback = prev.get("mcp_registry") or {
        "active_count": 7,
        "servers": [
            {"name": "gh-repro", "full_name": "io.github.dev-shiki/gh-repro", "version": "0.2.0", "transport": "OCI/stdio"},
            {"name": "ai-agent-guardrail-mcp", "full_name": "io.github.dev-shiki/ai-agent-guardrail-mcp", "version": "1.0.3", "transport": "HTTP"},
            {"name": "pkg-risk-radar", "full_name": "io.github.dev-shiki/pkg-risk-radar", "version": "1.0.4", "transport": "HTTP"},
            {"name": "outbound-domain-preflight", "full_name": "io.github.dev-shiki/outbound-domain-preflight", "version": "1.0.4", "transport": "HTTP"},
            {"name": "docs-changelog-mcp", "full_name": "io.github.dev-shiki/docs-changelog-mcp", "version": "1.0.2", "transport": "HTTP"},
        ],
    }
    try:
        url = f"https://registry.modelcontextprotocol.io/v0.1/servers?search={GITHUB_USER}"
        payload = http_get_json(url)
        assert isinstance(payload, dict)
        raw_entries = payload.get("servers") or []

        by_name: dict[str, dict] = {}
        for entry in raw_entries:
            srv = entry.get("server", entry)
            meta = (entry.get("_meta") or {}).get(
                "io.modelcontextprotocol.registry/official", {}
            )
            if meta and meta.get("status", "active") != "active":
                continue
            if meta and not meta.get("isLatest", True):
                continue

            full_name = str(srv.get("name", ""))
            if not full_name.startswith(f"io.github.{GITHUB_USER}/"):
                continue
            short_name = full_name.split("/", 1)[1]
            version = str(srv.get("version", "0.0.0")).lstrip("v")

            pkgs = srv.get("packages") or []
            remotes = srv.get("remotes") or []
            transport = "HTTP"
            if pkgs:
                reg_type = str(pkgs[0].get("registryType", "oci")).upper()
                tr_obj = pkgs[0].get("transport") or {}
                tr_type = tr_obj.get("type", "stdio") if isinstance(tr_obj, dict) else str(tr_obj)
                transport = f"{reg_type}/{tr_type}"
            elif remotes:
                r_type = str(remotes[0].get("type", "http")).lower()
                transport = "HTTP" if "http" in r_type else r_type.upper()

            by_name[short_name] = {
                "name": short_name,
                "full_name": full_name,
                "version": version,
                "transport": transport,
            }

        if not by_name:
            raise ValueError("MCP registry returned zero active servers")

        priority_rank = {name: idx for idx, name in enumerate(MCP_PRIORITY)}
        ordered = sorted(
            by_name.values(),
            key=lambda item: (
                0 if "stdio" in item["transport"].lower() else 1,
                priority_rank.get(item["name"], 999),
                item["name"],
            ),
        )
        status_map["mcp_registry"] = "live"
        return {
            "active_count": len(ordered),
            "servers": ordered,
        }
    except Exception as exc:
        print(f"[warn] mcp_registry fallback: {exc}", file=sys.stderr)
        status_map["mcp_registry"] = "lkg_fallback"
        return fallback


def collect_glama_score(prev: dict, status_map: dict[str, str]) -> dict:
    fallback = prev.get("glama") or {
        "grade": "A",
        "tool_defs_grade": "A",
    }
    try:
        svg_text = http_get_text(
            f"https://glama.ai/mcp/servers/{GITHUB_USER}/gh-repro/badges/score.svg"
        )
        m_overall = re.search(r"rated\s+([A-F][+-]?)\s+on\s+Glama", svg_text, re.IGNORECASE)
        m_tools = re.search(r"tool definitions rated\s+([A-F][+-]?)", svg_text, re.IGNORECASE)
        grade = m_overall.group(1).upper() if m_overall else "A"
        tool_grade = m_tools.group(1).upper() if m_tools else grade
        status_map["glama"] = "live"
        return {
            "grade": grade,
            "tool_defs_grade": tool_grade,
        }
    except Exception as exc:
        print(f"[warn] glama fallback: {exc}", file=sys.stderr)
        status_map["glama"] = "lkg_fallback"
        return fallback


def collect_flagship_and_gates(
    prev: dict, status_map: dict[str, str], github_token: str | None
) -> dict:
    fallback = prev.get("flagship") or {
        "repo": "gh-repro",
        "version": "v0.2.0",
        "asset_count": 12,
        "ci_pass": True,
        "manifest_lab_ci_pass": True,
    }
    try:
        rel = http_get_json(
            f"https://api.github.com/repos/{GITHUB_USER}/gh-repro/releases/latest",
            github_token=github_token,
        )
        assert isinstance(rel, dict)
        tag = str(rel.get("tag_name") or "v0.2.0")
        if not tag.startswith("v"):
            tag = f"v{tag}"
        assets = rel.get("assets") or []

        gh_runs = http_get_json(
            f"https://api.github.com/repos/{GITHUB_USER}/gh-repro/actions/runs?status=completed&per_page=3",
            github_token=github_token,
        )
        assert isinstance(gh_runs, dict)
        gh_latest = (gh_runs.get("workflow_runs") or [{}])[0]
        gh_ci_pass = gh_latest.get("conclusion") == "success"

        ml_runs = http_get_json(
            f"https://api.github.com/repos/{GITHUB_USER}/manifest-lab/actions/runs?status=completed&per_page=3",
            github_token=github_token,
        )
        assert isinstance(ml_runs, dict)
        ml_latest = (ml_runs.get("workflow_runs") or [{}])[0]
        ml_ci_pass = ml_latest.get("conclusion") == "success"

        status_map["flagship"] = "live"
        return {
            "repo": "gh-repro",
            "version": tag,
            "asset_count": len(assets),
            "ci_pass": bool(gh_ci_pass),
            "manifest_lab_ci_pass": bool(ml_ci_pass),
        }
    except Exception as exc:
        print(f"[warn] flagship fallback: {exc}", file=sys.stderr)
        status_map["flagship"] = "lkg_fallback"
        return fallback


def infer_pr_lang(
    slug: str,
    title: str,
    repo_lang_cache: dict[str, str],
    github_token: str | None,
) -> str:
    if slug in REPO_LANG_OVERRIDES:
        return REPO_LANG_OVERRIDES[slug]
    lower_title = title.lower()
    if "c99" in lower_title or "codegen/c" in lower_title:
        return "C99"
    if slug not in repo_lang_cache:
        try:
            repo_meta = http_get_json(
                f"https://api.github.com/repos/{slug}",
                github_token=github_token,
            )
            raw_lang = str((repo_meta if isinstance(repo_meta, dict) else {}).get("language") or "")
            repo_lang_cache[slug] = LANG_ABBREV.get(raw_lang, raw_lang[:3].upper() or "OSS")
        except Exception:
            repo_lang_cache[slug] = "OSS"
    return repo_lang_cache[slug]


def format_pr_ref(slug: str, number: int) -> str:
    full_ref = f"{slug}#{number}"
    if len(full_ref) <= 26:
        return full_ref
    repo_only = slug.split("/", 1)[-1]
    return f"{repo_only}#{number}"


def collect_external_prs(
    prev: dict, status_map: dict[str, str], github_token: str | None
) -> dict:
    fallback = prev.get("upstream_prs") or {
        "external_oss_count": 8,
        "all_external_count": 262,
        "top_prs": [
            {"slug": "gnoverse/gno-mcp", "number": 122, "display": "gnoverse/gno-mcp#122", "lang": "GO", "status": "OPEN"},
            {"slug": "datazip-inc/olake-go", "number": 1458, "display": "datazip-inc/olake-go#1458", "lang": "GO", "status": "OPEN"},
            {"slug": "datazip-inc/olake-go", "number": 1442, "display": "datazip-inc/olake-go#1442", "lang": "GO", "status": "OPEN"},
            {"slug": "limitlessprojects/Go-Hybrid", "number": 4496, "display": "Go-Hybrid#4496", "lang": "RS", "status": "OPEN"},
            {"slug": "bad-antics/lateralus-lang", "number": 64, "display": "lateralus-lang#64", "lang": "C99", "status": "OPEN"},
        ],
    }
    try:
        base_q = f"author:{GITHUB_USER} -user:{GITHUB_USER} is:public type:pr"
        all_resp = http_get_json(
            "https://api.github.com/search/issues?"
            + urllib.parse.urlencode({"q": base_q, "per_page": 30}),
            github_token=github_token,
        )
        assert isinstance(all_resp, dict)
        all_external_count = int(all_resp.get("total_count") or 0)

        org_exclusions = " ".join(f"-user:{org}" for org in EXCLUDED_PR_ORGS)
        oss_q = f"{base_q} {org_exclusions}"
        oss_resp = http_get_json(
            "https://api.github.com/search/issues?"
            + urllib.parse.urlencode({"q": oss_q, "per_page": 30}),
            github_token=github_token,
        )
        assert isinstance(oss_resp, dict)
        oss_count = int(oss_resp.get("total_count") or 0)
        items = oss_resp.get("items") or []

        repo_lang_cache: dict[str, str] = {}
        valid_prs: list[tuple[int, str, dict]] = []

        for rank, it in enumerate(items):
            repo_url = str(it.get("repository_url") or "")
            parts = repo_url.rstrip("/").split("/")
            if len(parts) < 2:
                continue
            slug = f"{parts[-2]}/{parts[-1]}"
            if slug in DIRECTORY_LISTING_REPOS or parts[-1].startswith("awesome-"):
                continue

            state = str(it.get("state") or "open").lower()
            merged = bool((it.get("pull_request") or {}).get("merged_at"))
            if state == "closed" and not merged:
                continue

            number = int(it["number"])
            title = str(it.get("title") or "")
            lang = infer_pr_lang(slug, title, repo_lang_cache, github_token)
            badge = "MERGED" if merged else "OPEN"
            valid_prs.append(
                (
                    rank,
                    slug,
                    {
                        "slug": slug,
                        "number": number,
                        "display": format_pr_ref(slug, number),
                        "lang": lang,
                        "status": badge,
                    },
                )
            )

        # Prioritize distinct upstream repositories first, then backfill chronologically.
        selected: list[tuple[int, dict]] = []
        used_ranks: set[int] = set()
        seen_slugs: set[str] = set()
        for rank, slug, pr_obj in valid_prs:
            if slug not in seen_slugs:
                seen_slugs.add(slug)
                used_ranks.add(rank)
                selected.append((rank, pr_obj))
                if len(selected) >= 5:
                    break
        if len(selected) < 5:
            for rank, _slug, pr_obj in valid_prs:
                if rank not in used_ranks:
                    used_ranks.add(rank)
                    selected.append((rank, pr_obj))
                    if len(selected) >= 5:
                        break

        selected.sort(key=lambda pair: pair[0])
        patch_candidates = [pr_obj for _rank, pr_obj in selected]

        if not patch_candidates:
            raise ValueError("Zero upstream patch candidates found")

        status_map["upstream_prs"] = "live"
        return {
            "external_oss_count": oss_count,
            "all_external_count": all_external_count,
            "top_prs": patch_candidates,
        }
    except Exception as exc:
        print(f"[warn] upstream_prs fallback: {exc}", file=sys.stderr)
        status_map["upstream_prs"] = "lkg_fallback"
        return fallback


def collect_systems_languages(
    prev: dict, status_map: dict[str, str], github_token: str | None
) -> dict:
    fallback = prev.get("languages") or {
        "scoped_repos": list(SYSTEMS_REPOS),
        "buckets": [
            {"label": "TypeScript", "bytes": 204912, "pct": 34.8},
            {"label": "Python", "bytes": 200230, "pct": 34.0},
            {"label": "Go", "bytes": 110235, "pct": 18.7},
            {"label": "Shell / K8s", "bytes": 76383, "pct": 12.5},
        ],
    }
    try:
        buckets_raw = {
            "TypeScript": 0,
            "Python": 0,
            "Go": 0,
            "Shell / K8s": 0,
        }
        for repo in SYSTEMS_REPOS:
            langs = http_get_json(
                f"https://api.github.com/repos/{GITHUB_USER}/{repo}/languages",
                github_token=github_token,
            )
            assert isinstance(langs, dict)
            for lang, byte_count in langs.items():
                n = int(byte_count)
                if lang in ("TypeScript", "JavaScript"):
                    buckets_raw["TypeScript"] += n
                elif lang == "Python":
                    buckets_raw["Python"] += n
                elif lang == "Go":
                    buckets_raw["Go"] += n
                elif lang in ("Shell", "Makefile", "Dockerfile", "PowerShell", "HCL"):
                    buckets_raw["Shell / K8s"] += n

        total = sum(buckets_raw.values())
        if total <= 0:
            raise ValueError("Zero total bytes across SYSTEMS_REPOS")

        ordered_labels = ("TypeScript", "Python", "Go", "Shell / K8s")
        buckets = []
        running_pct = 0.0
        for idx, label in enumerate(ordered_labels):
            b = buckets_raw[label]
            if idx < len(ordered_labels) - 1:
                pct = round((b / total) * 100.0, 1)
                running_pct += pct
            else:
                pct = round(max(0.0, 100.0 - running_pct), 1)
            buckets.append({"label": label, "bytes": b, "pct": pct})

        status_map["languages"] = "live"
        return {
            "scoped_repos": list(SYSTEMS_REPOS),
            "buckets": buckets,
        }
    except Exception as exc:
        print(f"[warn] languages fallback: {exc}", file=sys.stderr)
        status_map["languages"] = "lkg_fallback"
        return fallback


def compute_semantic_hash(semantic_state: dict) -> str:
    canonical = json.dumps(semantic_state, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Precision SVG Primitives (1px .5 hairline alignment, zero external assets)
# ---------------------------------------------------------------------------


def svg_reg_mark(cx: float, cy: float, color: str, arm: float = 3.0) -> str:
    return (
        f'<path d="M {cx - arm:.1f} {cy:.1f} H {cx + arm:.1f} '
        f'M {cx:.1f} {cy - arm:.1f} V {cy + arm:.1f}" '
        f'stroke="{color}" stroke-width="1" stroke-linecap="square"/>'
    )


def svg_pill(
    *,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    palette: PillPalette,
    font_size: float = 10.5,
    rx: float = 4.0,
) -> str:
    cx = x + (w / 2.0)
    # Optical vertical centering for cap-height (~0.35 * font_size below midpoint)
    ty = y + (h / 2.0) + (font_size * 0.35)
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx:.1f}" '
        f'fill="{palette.bg}" stroke="{palette.border}" stroke-width="1"/>'
        f'<text x="{cx:.1f}" y="{ty:.1f}" text-anchor="middle" '
        f'font-family=\'{MONO_STACK}\' font-size="{font_size}" font-weight="700" '
        f'fill="{palette.fg}">{esc(text)}</text>'
    )


def render_masthead_svg(data: dict, theme: Theme) -> str:
    mcp_count = data["mcp_registry"]["active_count"]
    glama_grade = data["glama"]["grade"]
    sync_date = data["sync_date"]

    grid_lines: list[str] = []
    for gx in range(472, 846, 24):
        grid_lines.append(
            f'<line x1="{gx}.5" y1="39" x2="{gx}.5" y2="145" '
            f'stroke="{theme.grid}" stroke-width="1" opacity="0.65"/>'
        )
    for gy in range(62, 146, 24):
        grid_lines.append(
            f'<line x1="472" y1="{gy}.5" x2="845" y2="{gy}.5" '
            f'stroke="{theme.grid}" stroke-width="1" opacity="0.65"/>'
        )

    reg_marks = "\n    ".join(
        [
            svg_reg_mark(12.5, 50.5, theme.reg_mark),
            svg_reg_mark(833.5, 50.5, theme.reg_mark),
            svg_reg_mark(12.5, 191.5, theme.reg_mark),
            svg_reg_mark(833.5, 191.5, theme.reg_mark),
        ]
    )

    pill_1 = svg_pill(
        x=28.5,
        y=149.5,
        w=224.0,
        h=28.0,
        text=f"MCP REGISTRY · {mcp_count} ACTIVE",
        palette=theme.emerald,
        font_size=13,
        rx=5.0,
    )
    pill_2 = svg_pill(
        x=264.5,
        y=149.5,
        w=208.0,
        h=28.0,
        text=f"GLAMA AUDIT · GRADE {glama_grade}",
        palette=theme.cyan,
        font_size=13,
        rx=5.0,
    )
    pill_3 = svg_pill(
        x=484.5,
        y=149.5,
        w=333.0,
        h=28.0,
        text="GO · RUST · TYPESCRIPT · PYTHON · K8S",
        palette=theme.neutral,
        font_size=13,
        rx=5.0,
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="846" height="204" viewBox="0 0 846 204" role="img" aria-label="Nanda Leo Ardana: Control Plane and Systems Engineering">
  <title>Nanda Leo Ardana: CLI Diagnostics, MCP Servers, and Cloud-Native Infrastructure</title>
  <defs>
    <clipPath id="clip-masthead-{theme.name}">
      <rect x="1" y="1" width="844" height="202" rx="9.5"/>
    </clipPath>
    <radialGradient id="glow-masthead-{theme.name}" cx="86%" cy="14%" r="44%">
      <stop offset="0%" stop-color="{theme.glow_color}" stop-opacity="{theme.glow_opacity}"/>
      <stop offset="100%" stop-color="{theme.glow_color}" stop-opacity="0"/>
    </radialGradient>
    <style>
      @keyframes pulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      .led-core {{ animation: pulse 3.2s ease-in-out infinite; }}
      @media (prefers-reduced-motion: reduce) {{
        .led-core {{ animation: none; }}
      }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="845" height="203" rx="10" fill="{theme.surface}" stroke="{theme.border}" stroke-width="1"/>
  <g clip-path="url(#clip-masthead-{theme.name})">
    <rect x="1" y="1" width="844" height="37.5" fill="{theme.surface_elev}"/>
    {"".join(grid_lines)}
    <rect x="360" y="1" width="485" height="202" fill="url(#glow-masthead-{theme.name})"/>
    <line x1="1" y1="38.5" x2="845" y2="38.5" stroke="{theme.divider}" stroke-width="1"/>
    {reg_marks}
  </g>
  <circle cx="34" cy="20" r="6" fill="{theme.emerald.fg}" opacity="0.18"/>
  <circle cx="34" cy="20" r="3.5" fill="{theme.emerald.fg}" class="led-core"/>
  <text x="48" y="24" font-family='{MONO_STACK}' font-size="12.5" font-weight="600" letter-spacing="0.3px" fill="{theme.ink_primary}">SHIKI // CONTROL PLANE &amp; SYSTEMS ENGINEERING</text>
  <text x="818" y="24" text-anchor="end" font-family='{MONO_STACK}' font-size="12" fill="{theme.ink_muted}">TANGERANG, ID (UTC+7) · SYNC {esc(sync_date)}</text>
  <text x="28" y="92" font-family='{SANS_STACK}' font-size="42" font-weight="700" letter-spacing="-0.8px" fill="{theme.ink_primary}">Nanda Leo Ardana</text>
  <text x="28" y="123" font-family='{SANS_STACK}' font-size="17.5" font-weight="400" fill="{theme.ink_secondary}">CLI Diagnostics, Model Context Protocol Servers &amp; Cloud-Native Infrastructure</text>
  {pill_1}
  {pill_2}
  {pill_3}
</svg>
"""


def card_chassis(
    *,
    card_id: str,
    title_attr: str,
    header_left: str,
    header_pill_svg: str,
    body_svg: str,
    theme: Theme,
) -> str:
    micro_grid = "".join(
        f'<line x1="{gx}.5" y1="1" x2="{gx}.5" y2="34" stroke="{theme.grid}" stroke-width="1" opacity="0.5"/>'
        for gx in range(284, 410, 20)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="412" height="200" viewBox="0 0 412 200" role="img" aria-label="{esc(title_attr)}">
  <title>{esc(title_attr)}</title>
  <defs>
    <clipPath id="clip-{card_id}-{theme.name}">
      <rect x="1" y="1" width="410" height="198" rx="9.5"/>
    </clipPath>
    <radialGradient id="glow-{card_id}-{theme.name}" cx="88%" cy="10%" r="48%">
      <stop offset="0%" stop-color="{theme.glow_color}" stop-opacity="{theme.glow_opacity}"/>
      <stop offset="100%" stop-color="{theme.glow_color}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect x="0.5" y="0.5" width="411" height="199" rx="10" fill="{theme.surface}" stroke="{theme.border}" stroke-width="1"/>
  <g clip-path="url(#clip-{card_id}-{theme.name})">
    <rect x="1" y="1" width="410" height="33.5" fill="{theme.surface_elev}"/>
    {micro_grid}
    <rect x="180" y="1" width="231" height="140" fill="url(#glow-{card_id}-{theme.name})"/>
    <line x1="1" y1="34.5" x2="411" y2="34.5" stroke="{theme.divider}" stroke-width="1"/>
  </g>
  <text x="16" y="21.5" font-family='{MONO_STACK}' font-size="11" font-weight="700" letter-spacing="0.3px" fill="{theme.ink_muted}">{esc(header_left)}</text>
  {header_pill_svg}
  {body_svg}
</svg>
"""


def render_card_flagship(data: dict, theme: Theme) -> str:
    flag = data["flagship"]
    glama = data["glama"]
    ver = str(flag["version"])
    asset_count = int(flag["asset_count"])
    ci_ok = bool(flag["ci_pass"])
    tool_grade = str(glama["tool_defs_grade"])

    header_pill = svg_pill(
        x=318.5,
        y=8.5,
        w=78.0,
        h=18.0,
        text="CI: PASS" if ci_ok else "CI: CHECK",
        palette=theme.emerald if ci_ok else theme.amber,
        font_size=10.5,
        rx=4.0,
    )
    ver_pill = svg_pill(
        x=98.5,
        y=43.5,
        w=54.0,
        h=19.0,
        text=truncate_chars(ver, 8),
        palette=theme.cyan,
        font_size=10.5,
        rx=4.0,
    )

    bus_rows = [
        ("BINARIES", f"{asset_count} cross-platform targets", theme.emerald.fg, None),
        ("CONTAINER", truncate_chars(f"ghcr.io/dev-shiki/gh-repro:{ver}", 35), theme.cyan.fg, None),
        ("REGISTRY", "io.github.dev-shiki/gh-repro", theme.emerald.fg, ("ACTIVE", theme.emerald)),
        ("QUALITY", f"Glama Verified · Tool Defs Grade {tool_grade}", theme.cyan.fg, None),
    ]
    row_ys = (105.0, 129.0, 153.0, 177.0)

    bus_parts: list[str] = [
        f'<path d="M 24 91 V {row_ys[-1]:.0f} H 38" fill="none" stroke="{theme.wire}" stroke-width="1.5"/>',
        f'<circle cx="24" cy="91" r="2" fill="{theme.ink_muted}"/>',
    ]
    for idx, ((channel, detail, dot_color, opt_badge), cy) in enumerate(zip(bus_rows, row_ys)):
        if idx < len(row_ys) - 1:
            bus_parts.append(
                f'<line x1="24" y1="{cy:.0f}" x2="38" y2="{cy:.0f}" stroke="{theme.wire}" stroke-width="1.5"/>'
                f'<circle cx="24" cy="{cy:.0f}" r="2.5" fill="{theme.surface}" stroke="{theme.wire}" stroke-width="1.5"/>'
            )
        else:
            bus_parts.append(
                f'<circle cx="24" cy="{cy:.0f}" r="2.5" fill="{theme.surface}" stroke="{theme.wire}" stroke-width="1.5"/>'
            )
        bus_parts.append(f'<circle cx="40" cy="{cy:.0f}" r="3" fill="{dot_color}"/>')
        bus_parts.append(
            f'<text x="50" y="{cy + 4:.1f}" font-family=\'{MONO_STACK}\' font-size="10.5" '
            f'font-weight="700" fill="{theme.ink_muted}">{esc(channel)}</text>'
        )
        bus_parts.append(
            f'<text x="122" y="{cy + 4:.1f}" font-family=\'{MONO_STACK}\' font-size="11" '
            f'fill="{theme.ink_primary}">{esc(detail)}</text>'
        )
        if opt_badge is not None:
            b_label, b_pal = opt_badge
            bus_parts.append(
                svg_pill(
                    x=342.5,
                    y=cy - 8.5,
                    w=54.0,
                    h=17.0,
                    text=b_label,
                    palette=b_pal,
                    font_size=9.5,
                    rx=3.5,
                )
            )

    body = f"""
  <text x="16" y="58" font-family='{SANS_STACK}' font-size="17" font-weight="700" fill="{theme.ink_primary}">gh-repro</text>
  {ver_pill}
  <text x="396" y="57" text-anchor="end" font-family='{MONO_STACK}' font-size="10.5" fill="{theme.ink_muted}">GO · EXT + MCP</text>
  <text x="16" y="77" font-family='{SANS_STACK}' font-size="12.5" fill="{theme.ink_secondary}">1-line local CI failure reproducer (gh ext + MCP)</text>
  <line x1="16" y1="87.5" x2="396" y2="87.5" stroke="{theme.divider}" stroke-width="1"/>
  {"\n  ".join(bus_parts)}"""

    return card_chassis(
        card_id="flagship",
        title_attr="Flagship Artifact Bus: gh-repro",
        header_left="01 // ARTIFACT & RELEASE BUS",
        header_pill_svg=header_pill,
        body_svg=body,
        theme=theme,
    )


def render_card_mcp(data: dict, theme: Theme) -> str:
    mcp = data["mcp_registry"]
    active_count = int(mcp["active_count"])
    servers = mcp["servers"][:5]
    remaining = max(0, active_count - len(servers))

    header_pill = svg_pill(
        x=316.5,
        y=8.5,
        w=80.0,
        h=18.0,
        text=f"{active_count} ACTIVE",
        palette=theme.emerald,
        font_size=10.5,
        rx=4.0,
    )

    row_parts: list[str] = []
    for idx, srv in enumerate(servers):
        cy = 52.0 + (idx * 25.0)
        name = truncate_chars(str(srv["name"]), 26)
        ver = "v" + str(srv["version"]).lstrip("v")
        transport = str(srv["transport"])
        is_stdio = "stdio" in transport.lower()
        t_palette = theme.cyan if is_stdio else theme.neutral

        row_parts.append(f'<circle cx="21" cy="{cy:.0f}" r="2.5" fill="{theme.emerald.fg}"/>')
        row_parts.append(
            f'<text x="31" y="{cy + 4:.1f}" font-family=\'{MONO_STACK}\' font-size="11.5" '
            f'font-weight="600" fill="{theme.ink_primary}">{esc(name)}</text>'
        )
        row_parts.append(
            f'<text x="234" y="{cy + 4:.1f}" font-family=\'{MONO_STACK}\' font-size="11" '
            f'fill="{theme.ink_secondary}">{esc(truncate_chars(ver, 9))}</text>'
        )
        row_parts.append(
            svg_pill(
                x=318.5,
                y=cy - 8.5,
                w=78.0,
                h=17.0,
                text=truncate_chars(transport, 10),
                palette=t_palette,
                font_size=10.0,
                rx=3.5,
            )
        )
        row_parts.append(
            f'<line x1="16" y1="{cy + 12.5:.1f}" x2="396" y2="{cy + 12.5:.1f}" '
            f'stroke="{theme.divider}" stroke-width="1"/>'
        )

    footer_text = (
        f"+ {remaining} more active servers under io.github.dev-shiki/*"
        if remaining > 0
        else "All active servers verified under io.github.dev-shiki/*"
    )
    row_parts.append(
        f'<text x="16" y="184" font-family=\'{MONO_STACK}\' font-size="10.5" '
        f'fill="{theme.ink_muted}">{esc(footer_text)}</text>'
    )

    return card_chassis(
        card_id="mcp",
        title_attr=f"Official MCP Registry Fleet: {active_count} Active Servers",
        header_left="02 // OFFICIAL MCP REGISTRY",
        header_pill_svg=header_pill,
        body_svg="\n  " + "\n  ".join(row_parts),
        theme=theme,
    )


def render_card_upstream(data: dict, theme: Theme) -> str:
    prs_info = data["upstream_prs"]
    pr_count = int(prs_info["external_oss_count"])
    top_prs = prs_info["top_prs"][:5]

    header_pill = svg_pill(
        x=290.5,
        y=8.5,
        w=106.0,
        h=18.0,
        text=f"{pr_count} EXTERNAL PRs",
        palette=theme.cyan,
        font_size=10.0,
        rx=4.0,
    )

    row_parts: list[str] = []
    for idx, pr in enumerate(top_prs):
        cy = 52.0 + (idx * 25.0)
        lang = truncate_chars(str(pr["lang"]), 4)
        display = truncate_chars(str(pr["display"]), 28)
        status = str(pr["status"]).upper()
        st_palette = theme.emerald if status == "MERGED" else theme.cyan

        row_parts.append(
            svg_pill(
                x=16.5,
                y=cy - 8.5,
                w=38.0,
                h=17.0,
                text=lang,
                palette=theme.neutral,
                font_size=9.5,
                rx=3.5,
            )
        )
        row_parts.append(
            f'<text x="64" y="{cy + 4:.1f}" font-family=\'{MONO_STACK}\' font-size="11.5" '
            f'font-weight="600" fill="{theme.ink_primary}">{esc(display)}</text>'
        )
        row_parts.append(
            svg_pill(
                x=330.5,
                y=cy - 8.5,
                w=66.0,
                h=17.0,
                text=status,
                palette=st_palette,
                font_size=9.5,
                rx=3.5,
            )
        )
        row_parts.append(
            f'<line x1="16" y1="{cy + 12.5:.1f}" x2="396" y2="{cy + 12.5:.1f}" '
            f'stroke="{theme.divider}" stroke-width="1"/>'
        )

    row_parts.append(
        f'<text x="16" y="184" font-family=\'{SANS_STACK}\' font-size="10.5" '
        f'fill="{theme.ink_muted}">Source diagnostics: supabase · pylance · caldera · gpu-operator · paperclip</text>'
    )

    return card_chassis(
        card_id="upstream",
        title_attr="Upstream Compiler and Protocol Patches",
        header_left="03 // UPSTREAM PATCH TRACE",
        header_pill_svg=header_pill,
        body_svg="\n  " + "\n  ".join(row_parts),
        theme=theme,
    )


def render_card_telemetry(data: dict, theme: Theme) -> str:
    flag = data["flagship"]
    buckets = data["languages"]["buckets"]
    ml_ok = bool(flag.get("manifest_lab_ci_pass", True))
    all_ok = bool(flag.get("ci_pass", True)) and ml_ok

    header_pill = svg_pill(
        x=284.5,
        y=8.5,
        w=112.0,
        h=18.0,
        text="ALL GATES PASS" if all_ok else "GATES ACTIVE",
        palette=theme.emerald if all_ok else theme.amber,
        font_size=10.0,
        rx=4.0,
    )

    parts: list[str] = []
    bar_colors = (
        theme.cyan.fg,
        theme.cyan.fg,
        theme.emerald.fg,
        theme.emerald.fg,
    )
    track_x = 104.0
    track_w = 236.0
    for idx, bucket in enumerate(buckets[:4]):
        cy = 49.0 + (idx * 18.0)
        label = str(bucket["label"])
        pct = float(bucket["pct"])
        fill_w = max(4.0, round((pct / 100.0) * track_w, 1))
        color = bar_colors[idx % len(bar_colors)]

        parts.append(
            f'<text x="16" y="{cy + 3.5:.1f}" font-family=\'{MONO_STACK}\' font-size="10.5" '
            f'font-weight="600" fill="{theme.ink_primary}">{esc(label)}</text>'
        )
        parts.append(
            f'<rect x="{track_x:.1f}" y="{cy - 3.5:.1f}" width="{track_w:.1f}" height="7" '
            f'rx="3.5" fill="{theme.track_bg}"/>'
        )
        parts.append(
            f'<rect x="{track_x:.1f}" y="{cy - 3.5:.1f}" width="{fill_w:.1f}" height="7" '
            f'rx="3.5" fill="{color}"/>'
        )
        parts.append(
            f'<text x="396" y="{cy + 3.5:.1f}" text-anchor="end" font-family=\'{MONO_STACK}\' '
            f'font-size="10.5" font-weight="600" fill="{theme.ink_secondary}">{pct:.1f}%</text>'
        )

    parts.append(
        f'<line x1="16" y1="118.5" x2="396" y2="118.5" stroke="{theme.divider}" stroke-width="1"/>'
    )

    cells = [
        (16.5, 125.5, "devops-portfolio", "K8s · ArgoCD · OTel"),
        (211.5, 125.5, "manifest-lab", "Pages CI PASS" if ml_ok else "Pages CI CHECK"),
        (16.5, 160.5, "capital-guard", "SPL Token-2022"),
        (211.5, 160.5, "release-gate", "Static QA Runner"),
    ]
    for cx, cy, c_title, c_sub in cells:
        parts.append(
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="184" height="30" rx="5" '
            f'fill="{theme.cell_bg}" stroke="{theme.border}" stroke-width="1"/>'
        )
        parts.append(
            f'<circle cx="{cx + 10:.1f}" cy="{cy + 10.5:.1f}" r="2.5" fill="{theme.emerald.fg}"/>'
        )
        parts.append(
            f'<text x="{cx + 18:.1f}" y="{cy + 14:.1f}" font-family=\'{MONO_STACK}\' font-size="10.5" '
            f'font-weight="700" fill="{theme.ink_primary}">{esc(c_title)}</text>'
        )
        parts.append(
            f'<text x="{cx + 18:.1f}" y="{cy + 25.5:.1f}" font-family=\'{SANS_STACK}\' font-size="10" '
            f'fill="{theme.ink_secondary}">{esc(c_sub)}</text>'
        )

    return card_chassis(
        card_id="telemetry",
        title_attr="Infrastructure and Code Telemetry",
        header_left="04 // SYSTEMS & PIPELINE MATRIX",
        header_pill_svg=header_pill,
        body_svg="\n  " + "\n  ".join(parts),
        theme=theme,
    )


def build_all_svgs(data: dict) -> dict[str, str]:
    outputs: dict[str, str] = {}
    for theme in THEMES:
        suffix = theme.name
        outputs[f"masthead-{suffix}.svg"] = render_masthead_svg(data, theme)
        outputs[f"card-flagship-{suffix}.svg"] = render_card_flagship(data, theme)
        outputs[f"card-mcp-{suffix}.svg"] = render_card_mcp(data, theme)
        outputs[f"card-upstream-{suffix}.svg"] = render_card_upstream(data, theme)
        outputs[f"card-telemetry-{suffix}.svg"] = render_card_telemetry(data, theme)

    for filename, content in outputs.items():
        try:
            ET.fromstring(content)
        except ET.ParseError as exc:
            raise RuntimeError(f"Invalid XML generated for {filename}: {exc}") from exc
    return outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate SVGs and telemetry.json even when state_sha256 is unchanged.",
    )
    args = parser.parse_args(argv)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    github_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None
    prev = load_previous_telemetry()
    status_map: dict[str, str] = {}

    semantic_state = {
        "schema_version": 1,
        "mcp_registry": collect_mcp_registry(prev, status_map),
        "glama": collect_glama_score(prev, status_map),
        "flagship": collect_flagship_and_gates(prev, status_map, github_token),
        "upstream_prs": collect_external_prs(prev, status_map, github_token),
        "languages": collect_systems_languages(prev, status_map, github_token),
    }
    new_hash = compute_semantic_hash(semantic_state)

    expected_svgs = [
        ASSETS_DIR / f"{stem}-{mode}.svg"
        for stem in ("masthead", "card-flagship", "card-mcp", "card-upstream", "card-telemetry")
        for mode in ("dark", "light")
    ]
    all_svgs_exist = all(p.exists() for p in expected_svgs)

    if not args.force and prev.get("state_sha256") == new_hash and all_svgs_exist:
        print(f"No semantic telemetry delta (state_sha256={new_hash[:12]}). Skipping rewrite.")
        return 0

    now_wib = datetime.now(WIB)
    full_telemetry = {
        **semantic_state,
        "state_sha256": new_hash,
        "sync_date": now_wib.strftime("%Y-%m-%d"),
        "generated_at": now_wib.isoformat(timespec="seconds"),
        "source_status": status_map,
    }

    svgs = build_all_svgs(full_telemetry)
    for filename, svg_xml in svgs.items():
        (ASSETS_DIR / filename).write_text(svg_xml, encoding="utf-8", newline="\n")

    TELEMETRY_PATH.write_text(
        json.dumps(full_telemetry, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(
        f"Rendered {len(svgs)} SVGs + telemetry.json "
        f"(state_sha256={new_hash[:12]}, sources={status_map})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
