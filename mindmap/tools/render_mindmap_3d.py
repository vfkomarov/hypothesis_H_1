#!/usr/bin/env python3
"""Zero-dependency declarative 3D interactive graph renderer for {H_1} Mind Map JSON -> HTML5 Canvas.

Uses only Python 3 standard library and produces a 100% offline self-contained HTML file
with zero external CDN / JavaScript / CSS dependencies.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any


def build_track_map(tracks_dir: Path | None) -> dict[str, str]:
    """Map two-digit track ID ('01'..'30') -> filename ('01_slug.md')."""
    mapping: dict[str, str] = {}
    if not tracks_dir or not tracks_dir.exists():
        return mapping
    for p in sorted(tracks_dir.iterdir()):
        if not p.is_file() or p.suffix != ".md":
            continue
        m = re.match(r"^(\d{2})_.+\.md$", p.name)
        if m and m.group(1) != "00":
            mapping[m.group(1)] = p.name
    return mapping


def get_lang(obj: Any, lang: str, fallback: str = "") -> str:
    if isinstance(obj, dict):
        return str(obj.get(lang) or obj.get("ua") or obj.get("en") or fallback)
    if isinstance(obj, str):
        return obj
    return fallback


def validate(
    data: dict[str, Any],
    html_text: str,
    track_map: dict[str, str],
) -> list[str]:
    errors: list[str] = []
    layers = data.get("layers", {})
    nodes = data.get("nodes", [])
    edges = data.get("edges", [])
    nodes_by_id: dict[str, dict[str, Any]] = {}
    referenced_tracks: set[str] = set()

    for n in nodes:
        nid = n.get("id")
        if not nid:
            errors.append("Node missing 'id'")
            continue
        if nid in nodes_by_id:
            errors.append(f"Duplicate node id: {nid}")
        nodes_by_id[nid] = n
        if n.get("layer") not in layers:
            errors.append(f"Node '{nid}' references unknown layer '{n.get('layer')}'")

    for n in nodes:
        nid = n["id"]
        parent = n.get("parent")
        if parent and parent not in nodes_by_id:
            errors.append(f"Node '{nid}' references missing parent '{parent}'")
        for tid in n.get("tracks") or []:
            referenced_tracks.add(tid)
            if track_map and tid not in track_map:
                errors.append(f"Node '{nid}' references missing track ID '{tid}'")

    if track_map:
        missing_cov = sorted(set(track_map.keys()) - referenced_tracks)
        if missing_cov:
            errors.append(f"Uncovered tracks (not linked to any node): {missing_cov}")

    for i, e in enumerate(edges):
        for end in ("from", "to"):
            ref = e.get(end)
            if ref not in nodes_by_id:
                errors.append(f"Edge #{i} references missing node '{ref}' in '{end}'")

    # Validate optional declarative 'year' field (all-or-nothing when present)
    year_nodes = [n for n in nodes if "year" in n]
    if year_nodes:
        for n in nodes:
            nid = n["id"]
            if "year" not in n:
                errors.append(f"Node '{nid}' missing 'year' (required when any node defines 'year')")
            else:
                y = n["year"]
                if not isinstance(y, int) or isinstance(y, bool) or not (2010 <= y <= 2030):
                    errors.append(f"Node '{nid}' has invalid year '{y}' (expected integer 2010..2030)")

    # Ensure strictly offline: no external script/stylesheet/font/import references
    ext_patterns = [
        r"""<script[^>]+src\s*=\s*["']https?://""",
        r"""<link[^>]+href\s*=\s*["']https?://""",
        r"""@import\s+url\(["']?https?://""",
        r"""url\(["']?https?://""",
    ]
    for pat in ext_patterns:
        if re.search(pat, html_text, flags=re.IGNORECASE):
            errors.append(f"External network resource detected matching pattern: {pat}")

    return errors


def render_3d_html(
    data: dict[str, Any],
    track_map: dict[str, str],
    viewer_2d_filename: str,
) -> str:
    payload = {
        "meta": data.get("meta", {}),
        "canvas": data.get("canvas", {"width": 1800, "height": 2160}),
        "layers": data.get("layers", {}),
        "nodes": data.get("nodes", []),
        "edges": data.get("edges", []),
        "trackMap": track_map,
        "viewer2d": viewer_2d_filename,
    }
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    title_raw = get_lang(data.get("meta", {}).get("title"), "ua", "{H_1} Mind Map")
    title = html.escape(f"{title_raw} — 3D Graph Lab")
    viewer_2d_esc = html.escape(viewer_2d_filename)

    template = r"""<!DOCTYPE html>
<html lang="uk" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__TITLE__</title>
<style>
  :root {
    --bg: #0f141e;
    --bg-vignette: #182235;
    --panel: rgba(17, 23, 35, 0.92);
    --panel-solid: #111723;
    --border: rgba(148, 163, 184, 0.22);
    --text: #e5ecf6;
    --muted: #93a3b8;
    --accent: #38bdf8;
    --accent-bg: rgba(56, 189, 248, 0.16);
    --btn-bg: rgba(30, 41, 59, 0.85);
    --btn-hover: rgba(51, 65, 85, 0.95);
    --chip-bg: rgba(30, 41, 59, 0.72);
    --input-bg: rgba(15, 23, 42, 0.9);
    --card-bg: rgba(30, 41, 59, 0.45);
    --link-bg: rgba(56, 189, 248, 0.12);
    --link-border: rgba(56, 189, 248, 0.32);
    --danger: #f87171;
    --ok: #34d399;
    --warn: #fbbf24;
  }
  html[data-theme="light"] {
    --bg: #f3f5f8;
    --bg-vignette: #ffffff;
    --panel: rgba(255, 255, 255, 0.94);
    --panel-solid: #ffffff;
    --border: rgba(15, 23, 42, 0.14);
    --text: #182230;
    --muted: #556274;
    --accent: #2563eb;
    --accent-bg: rgba(37, 99, 235, 0.12);
    --btn-bg: #ffffff;
    --btn-hover: #eff3f8;
    --chip-bg: #f8fafc;
    --input-bg: #ffffff;
    --card-bg: #f1f5f9;
    --link-bg: #eff6ff;
    --link-border: #bfdbfe;
    --danger: #dc2626;
    --ok: #16a34a;
    --warn: #d97706;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    height: 100%;
    overflow: hidden;
    font-family: "Segoe UI", Inter, system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
  }
  body {
    display: flex;
    flex-direction: column;
  }
  .topbar {
    background: var(--panel);
    border-bottom: 1px solid var(--border);
    backdrop-filter: blur(8px);
    z-index: 20;
    padding: 6px 12px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .toolbar-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
  }
  .toolbar-group {
    display: flex;
    align-items: center;
    gap: 3px;
    padding-right: 6px;
    border-right: 1px solid var(--border);
  }
  .toolbar-group:last-child {
    border-right: none;
    padding-right: 0;
  }
  .spacer { flex: 1 1 auto; }
  button, .nav-btn {
    border: 1px solid var(--border);
    background: var(--btn-bg);
    color: var(--text);
    padding: 3px 6px;
    border-radius: 6px;
    font-size: 10.8px;
    font-weight: 600;
    cursor: pointer;
    text-decoration: none;
    display: inline-flex;
    align-items: center;
    gap: 3px;
    transition: background 0.12s, border-color 0.12s, color 0.12s;
    white-space: nowrap;
  }
  button:hover, .nav-btn:hover {
    background: var(--btn-hover);
  }
  button.active {
    background: var(--accent);
    border-color: var(--accent);
    color: #fff;
  }
  html[data-theme="dark"] button.active {
    color: #06131f;
  }
  button.chip {
    padding: 2px 8px;
    font-size: 11px;
    border-radius: 999px;
    background: var(--chip-bg);
  }
  button.chip.active {
    background: var(--accent-bg);
    border-color: var(--accent);
    color: var(--accent);
  }
  .layer-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    display: inline-block;
    border: 1px solid rgba(255,255,255,0.45);
  }
  .search {
    padding: 3px 6px;
    border: 1px solid var(--border);
    background: var(--input-bg);
    color: var(--text);
    border-radius: 6px;
    font-size: 10.8px;
    width: 114px;
    outline: none;
  }
  .search:focus { border-color: var(--accent); }
  .brand {
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.02em;
    color: var(--text);
    padding: 0 4px 0 2px;
  }
  .workspace {
    flex: 1 1 auto;
    display: flex;
    min-height: 0;
    position: relative;
    overflow: hidden;
  }
  .side-panel {
    background: var(--panel);
    backdrop-filter: blur(8px);
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 10px;
    z-index: 10;
    transition: width 0.16s ease, padding 0.16s ease, opacity 0.16s ease;
  }
  .side-panel.left {
    width: 256px;
    padding: 12px;
    border-right: 1px solid var(--border);
  }
  .side-panel.right {
    width: 292px;
    padding: 12px;
    border-left: 1px solid var(--border);
  }
  .side-panel.collapsed {
    width: 0 !important;
    padding: 0 !important;
    border: none !important;
    overflow: hidden !important;
    opacity: 0;
  }
  .stage {
    flex: 1 1 auto;
    position: relative;
    min-width: 0;
    overflow: hidden;
    background: radial-gradient(circle at 50% 48%, var(--bg-vignette) 0%, var(--bg) 72%);
  }
  canvas#scene {
    display: block;
    width: 100%;
    height: 100%;
    cursor: grab;
  }
  canvas#scene.orbiting { cursor: grabbing; }
  canvas#scene.hover-node { cursor: pointer; }
  canvas#scene.drag-node { cursor: move; }
  .hud-hint {
    position: absolute;
    left: 10px;
    bottom: 8px;
    font-size: 10.2px;
    color: var(--muted);
    background: var(--panel);
    border: 1px solid var(--border);
    padding: 3px 8px;
    border-radius: 999px;
    pointer-events: none;
    backdrop-filter: blur(6px);
    max-width: 52%;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .hud-mode {
    position: absolute;
    right: 10px;
    bottom: 8px;
    font-size: 10.2px;
    color: var(--muted);
    background: var(--panel);
    border: 1px solid var(--border);
    padding: 3px 8px;
    border-radius: 999px;
    pointer-events: none;
    backdrop-filter: blur(6px);
    max-width: 44%;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .panel-title {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    font-weight: 700;
    margin: 2px 0 4px 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .control-block {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 10px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .slider-row {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .slider-head {
    display: flex;
    justify-content: space-between;
    font-size: 11.5px;
  }
  .slider-head span.val {
    font-variant-numeric: tabular-nums;
    color: var(--accent);
    font-weight: 700;
  }
  input[type="range"] {
    width: 100%;
    accent-color: var(--accent);
    cursor: pointer;
    margin: 0;
  }
  .toggle-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 11.5px;
    cursor: pointer;
    user-select: none;
  }
  .toggle-row input {
    accent-color: var(--accent);
    cursor: pointer;
  }
  .seg-group {
    display: flex;
    gap: 3px;
  }
  .seg-group button {
    flex: 1 1 0;
    justify-content: center;
    padding: 3px 4px;
    font-size: 10.5px;
  }
  .metrics-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }
  .metric-card {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 6px 8px;
  }
  .metric-label {
    font-size: 10px;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .metric-val {
    font-size: 14px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    margin-top: 1px;
  }
  .hub-list, .link-list {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .hub-btn, .link-chip, .link-list a {
    font-size: 11.5px;
    color: var(--accent);
    text-decoration: none;
    padding: 4px 8px;
    border: 1px solid var(--link-border);
    background: var(--link-bg);
    border-radius: 6px;
    cursor: pointer;
    text-align: left;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    width: 100%;
    font-weight: 600;
  }
  .hub-btn:hover, .link-chip:hover, .link-list a:hover {
    background: var(--accent-bg);
  }
  .hub-deg {
    font-variant-numeric: tabular-nums;
    color: var(--muted);
    font-size: 10.5px;
    font-weight: 700;
    flex-shrink: 0;
  }
  .node-card {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .node-card h2 {
    margin: 0;
    font-size: 15px;
    line-height: 1.28;
  }
  .badge-layer {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 700;
    border: 1px solid rgba(255,255,255,0.2);
  }
  .badge-year {
    display: inline-block;
    padding: 2px 7px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    background: var(--accent-bg);
    color: var(--accent);
    border: 1px solid var(--link-border);
  }
  .node-sub {
    font-size: 11.5px;
    color: var(--muted);
  }
  .node-desc {
    font-size: 12px;
    line-height: 1.48;
  }
  .empty-note {
    font-size: 11.5px;
    color: var(--muted);
    line-height: 1.45;
  }
  .pin-btn.pinned {
    background: var(--warn);
    border-color: var(--warn);
    color: #1f1600;
  }
  .divider {
    height: 1px;
    background: var(--border);
    margin: 2px 0;
  }
</style>
</head>
<body>
<header class="topbar">
  <div class="toolbar-row">
    <div class="toolbar-group">
      <span class="brand">{H₁} 3D Lab</span>
    </div>
    <div class="toolbar-group" id="lang-switch">
      <button data-lang="ua" class="active">UA</button>
      <button data-lang="en">EN</button>
    </div>
    <div class="toolbar-group">
      <button id="theme-toggle">Light</button>
    </div>
    <div class="toolbar-group" id="mode-switch"></div>
    <div class="spacer"></div>
    <div class="toolbar-group">
      <input class="search" id="search-box" type="search" placeholder="Пошук вузла / треку...">
    </div>
    <div class="toolbar-group">
      <button id="btn-play" class="active">Пауза</button>
      <button id="btn-autorot" class="active">Оберт</button>
      <button id="btn-shake">Струсити</button>
      <button id="btn-reset">Скинути вид</button>
    </div>
    <div class="toolbar-group">
      <button id="toggle-left" class="active">Параметри</button>
      <button id="toggle-right" class="active">Інспектор</button>
      <a class="nav-btn" id="link-2d" href="__VIEWER_2D__">← 2D Мапа</a>
    </div>
  </div>
  <div class="toolbar-row" id="layer-filters"></div>
</header>

<main class="workspace">
  <aside class="side-panel left" id="left-panel"></aside>
  <section class="stage" id="stage">
    <canvas id="scene"></canvas>
    <div class="hud-hint" id="hud-hint"></div>
    <div class="hud-mode" id="hud-mode"></div>
  </section>
  <aside class="side-panel right" id="right-panel"></aside>
</main>

<script>
const DATA = __PAYLOAD_JSON__;

(function () {
  "use strict";

  // ---------------- Localization ----------------
  const I18N = {
    ua: {
      searchPh: "Пошук вузла / треку...",
      pause: "Пауза",
      play: "Старт",
      autorot: "Оберт",
      shake: "Струсити",
      resetView: "Скинути",
      paramsBtn: "Параметри",
      inspectorBtn: "Інспектор",
      link2d: "← 2D Мапа",
      themeToLight: "Світла",
      themeToDark: "Темна",
      allLayers: "Усі",
      hint: "Тягнути: орбіта · Shift/ПКМ: зсув · Колесо: зум · Вузол: 3D-перетяг · 2×клік: пін",
      modes: {
        connectivity: "Зв’язність",
        layers: "Шари (Y)",
        shells: "Сфери ядра",
        relief2d: "2D→3D",
        tracks: "Треки",
        timeline: "Хронологія"
      },
      modeDesc: {
        connectivity: "Хаби з високою центральністю тяжіють до ядра хмари",
        layers: "Вертикальна стратифікація за шарами, вільні X/Z зв’язки",
        shells: "Концентричні 3D-оболонки R ∝ (1 − центральність)",
        relief2d: "X/Y із пласкої карти v2, Z із шару; зменште «Сила критерію» → морфінг",
        tracks: "Спільні треки 01–30 формують тематичні 3D-сектори",
        timeline: "Вісь часу X: 2013 → 2020 ··· 2026 (генетичний розвій {H₁})"
      },
      secTimeline: "Хронологічний зріз",
      slYear: "Показати до року",
      evoPlay: "▶ Еволюція",
      evoStop: "■ Стоп",
      evoAll: "Усі",
      secPhysics: "Параметри взаємодій",
      secVisual: "Візуалізація",
      slCriteria: "Сила критерію",
      slSpring: "Пружність зв’язків",
      slRepulsion: "Відштовхування",
      slHierarchy: "Ієрархія кластерів",
      slTracks: "Зв’язок за треками",
      slDamping: "Демпфування",
      lblMode: "Підписи вузлів",
      lblAll: "Усі",
      lblHubs: "Хаби+Hover",
      lblOff: "Вимк",
      tgShells: "Оболонки кластерів",
      tgTrackLines: "Пунктир спільних треків",
      tgSizeByDeg: "Розмір сфер за зв’язністю",
      tgPulses: "Напрямні імпульси",
      secTelemetry: "Телеметрія мережі",
      mNodes: "Вузли / Ребра",
      mStress: "Стрес (E)",
      mAvgLen: "Сер. довжина",
      mPinned: "Закріплено",
      secHubs: "Топ-6 хабів (за степенем)",
      emptySel: "Клікніть вузол у 3D-хмарі або хаб вище, щоб побачити метрики, сусідів і треки <code>tracks/01..30</code>.",
      mInOut: "In / Out",
      mTwoHop: "2-hop охоплення",
      mCluster: "Кластеризація",
      mEdgeStress: "Сер. стрес ребер",
      pin: "Закріпити в 3D",
      unpin: "Відкріпити",
      focusCam: "Фокус",
      secTracks: "Пов’язані треки",
      secIn: "Вхідні зв’язки",
      secOut: "Вихідні зв’язки",
      secShared: "Спільні треки (сусіди)"
    },
    en: {
      searchPh: "Search node / track...",
      pause: "Pause",
      play: "Run",
      autorot: "Orbit",
      shake: "Shake",
      resetView: "Reset",
      paramsBtn: "Controls",
      inspectorBtn: "Inspector",
      link2d: "← 2D Map",
      themeToLight: "Light",
      themeToDark: "Dark",
      allLayers: "All",
      hint: "Drag: orbit · Shift/RMB: pan · Wheel: zoom · Drag node: move in 3D · Dbl-click: pin",
      modes: {
        connectivity: "Connectivity",
        layers: "Layers (Y)",
        shells: "Core Shells",
        relief2d: "2D→3D",
        tracks: "Tracks",
        timeline: "Timeline"
      },
      modeDesc: {
        connectivity: "High-centrality hubs gravitate toward the cloud core",
        layers: "Vertical Y stratification by layer, free relational X/Z",
        shells: "Concentric 3D shells R ∝ (1 − centrality)",
        relief2d: "X/Y anchored to v2 2D map, Z by layer; lower Criterion Force to morph",
        tracks: "Shared tracks 01–30 cluster into thematic 3D sectors",
        timeline: "Time axis X: 2013 → 2020 ··· 2026 ({H₁} genesis & evolution)"
      },
      secTimeline: "Time Slice",
      slYear: "Show up to year",
      evoPlay: "▶ Evolve",
      evoStop: "■ Stop",
      evoAll: "All",
      secPhysics: "Interaction Parameters",
      secVisual: "Visualization",
      slCriteria: "Criterion Force",
      slSpring: "Edge Elasticity",
      slRepulsion: "Repulsion",
      slHierarchy: "Cluster Hierarchy",
      slTracks: "Shared-Track Coupling",
      slDamping: "Damping",
      lblMode: "Node Labels",
      lblAll: "All",
      lblHubs: "Hubs+Hover",
      lblOff: "Off",
      tgShells: "Cluster Shells",
      tgTrackLines: "Shared-Track Dashes",
      tgSizeByDeg: "Size Spheres by Degree",
      tgPulses: "Directional Pulses",
      secTelemetry: "Network Telemetry",
      mNodes: "Nodes / Edges",
      mStress: "Stress (E)",
      mAvgLen: "Avg Length",
      mPinned: "Pinned",
      secHubs: "Top-6 Hubs (by degree)",
      emptySel: "Click any node in the 3D cloud or a hub above to inspect metrics, neighbors, and <code>tracks/01..30</code> links.",
      mInOut: "In / Out",
      mTwoHop: "2-hop Reach",
      mCluster: "Clustering",
      mEdgeStress: "Mean Edge Stress",
      pin: "Pin in 3D",
      unpin: "Unpin",
      focusCam: "Focus",
      secTracks: "Linked Tracks",
      secIn: "Incoming Edges",
      secOut: "Outgoing Edges",
      secShared: "Shared-Track Peers"
    }
  };

  function tr(obj) {
    if (!obj) return "";
    return typeof obj === "string" ? obj : (obj[state.lang] || obj.ua || obj.en || "");
  }
  function cleanLabel(n) {
    return tr(n.label)
      .replace(/Самоорганізо-\s*\n\s*вана/g, "Самоорганізована")
      .replace(/Самоподіб-\s*\n\s*ність/g, "Самоподібність")
      .replace(/-\s*\n\s*/g, "-")
      .replace(/\s*\n\s*/g, " ");
  }

  // ---------------- Deterministic PRNG ----------------
  function mulberry32(seed) {
    let a = seed >>> 0;
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const rand = mulberry32(20261219);

  // ---------------- Timeline Milestones & URL Params ----------------
  const VALID_MODES = ["connectivity", "layers", "shells", "relief2d", "tracks", "timeline"];
  const urlParams = new URLSearchParams(window.location.search || "");
  const initialModeParam = urlParams.get("mode");
  const initialMode = VALID_MODES.includes(initialModeParam) ? initialModeParam : "connectivity";

  const rawYears = Array.from(new Set(
    DATA.nodes.map(n => Number(n.year)).filter(y => Number.isFinite(y) && y > 0)
  )).sort((a, b) => a - b);
  const MILESTONE_YEARS = rawYears.length ? rawYears : [2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2026];
  const MIN_YEAR = MILESTONE_YEARS[0];
  const MAX_YEAR = MILESTONE_YEARS[MILESTONE_YEARS.length - 1];

  // Piecewise spacing: equal unit steps for <= 1-year gaps, 1.45x step for multi-year leap (e.g. 2020 -> 2026)
  const YEAR_X = {};
  const yearSegs = [];
  let cumW = 0;
  for (let i = 0; i < MILESTONE_YEARS.length; i++) {
    if (i > 0) {
      const gap = MILESTONE_YEARS[i] - MILESTONE_YEARS[i - 1];
      const stepW = gap > 1 ? 1.45 : 1.0;
      yearSegs.push({ from: MILESTONE_YEARS[i - 1], to: MILESTONE_YEARS[i], gap, isJump: gap > 1 });
      cumW += stepW;
    }
    YEAR_X[MILESTONE_YEARS[i]] = cumW;
  }
  const TL_MIN_X = -410, TL_MAX_X = 410;
  MILESTONE_YEARS.forEach(y => {
    YEAR_X[y] = cumW > 0 ? TL_MIN_X + (YEAR_X[y] / cumW) * (TL_MAX_X - TL_MIN_X) : 0;
  });
  function yearToX(y) {
    if (YEAR_X[y] !== undefined) return YEAR_X[y];
    if (y <= MIN_YEAR) return TL_MIN_X;
    if (y >= MAX_YEAR) return TL_MAX_X;
    for (let i = 1; i < MILESTONE_YEARS.length; i++) {
      const y0 = MILESTONE_YEARS[i - 1], y1 = MILESTONE_YEARS[i];
      if (y >= y0 && y <= y1) {
        const t = (y - y0) / (y1 - y0);
        return YEAR_X[y0] + t * (YEAR_X[y1] - YEAR_X[y0]);
      }
    }
    return 0;
  }

  const parsedYearParam = parseInt(urlParams.get("year") || "", 10);
  const initialYearCutoff = Number.isFinite(parsedYearParam)
    ? Math.max(MIN_YEAR, Math.min(MAX_YEAR, parsedYearParam))
    : MAX_YEAR;

  // ---------------- State ----------------
  const state = {
    lang: "ua",
    theme: "dark",
    mode: initialMode,
    activeLayer: "all",
    search: "",
    running: true,
    autoRotate: initialMode !== "timeline",
    yearCutoff: initialYearCutoff,
    yearPlaying: false,
    showLeft: true,
    showRight: true,
    labelMode: "hubs", // all | hubs | off
    showShells: true,
    showTrackLines: false,
    sizeByDeg: true,
    showPulses: true,
    selectedId: null,
    hoverId: null,
    params: {
      criteria: 1.0,
      spring: 1.0,
      repulsion: 1.0,
      hierarchy: 1.0,
      trackPull: 0.45,
      damping: 0.86
    }
  };

  const cam = {
    yaw: initialMode === "timeline" ? 0.14 : 0.48,
    pitch: initialMode === "timeline" ? 0.16 : 0.28,
    dist: initialMode === "timeline" ? 1120 : 840,
    targetX: 0,
    targetY: 0,
    targetZ: 0,
    goalTX: 0,
    goalTY: 0,
    goalTZ: 0,
    panX: 0,
    panY: 0,
    fov: 820
  };

  // ---------------- Graph Construction & Metrics ----------------
  const cw = (DATA.canvas && DATA.canvas.width) || 1800;
  const ch = (DATA.canvas && DATA.canvas.height) || 2160;
  const LAYER_Y = {
    layer1: -270,
    layer2: -105,
    dark: -40,
    seed: 0,
    bridge: 25,
    layer3: 145,
    layer4: 275
  };

  const nodes = DATA.nodes.map((raw, idx) => {
    const nx = (Number(raw.x) - cw / 2) * 0.44;
    const ny = (Number(raw.y) - ch / 2) * 0.36;
    const ly = LAYER_Y[raw.layer] !== undefined ? LAYER_Y[raw.layer] : 0;
    const nz = (rand() - 0.5) * 180 + ly * 0.15;
    const nYear = Number.isFinite(Number(raw.year)) ? Number(raw.year) : 2015;
    return {
      ...raw,
      idx,
      year: nYear,
      timelineX: yearToX(nYear),
      x: nx, y: ny, z: nz,
      vx: 0, vy: 0, vz: 0,
      fx: 0, fy: 0, fz: 0,
      home2dX: nx,
      home2dY: ny,
      home2dZ: ly * 0.52,
      sectorX: 0, sectorY: 0, sectorZ: 0,
      baseR: Number(raw.r || 36),
      inDeg: 0, outDeg: 0, deg: 0, wDeg: 0,
      centrality: 0,
      twoHop: 0,
      clustering: 0,
      pinned: false,
      radius3d: 14,
      sx: 0, sy: 0, sz: 1, pScale: 1, pr: 12, visible: true
    };
  });
  const nodesById = Object.fromEntries(nodes.map(n => [n.id, n]));
  const N = nodes.length;

  const edges = DATA.edges
    .filter(e => nodesById[e.from] && nodesById[e.to])
    .map((e, idx) => ({
      ...e,
      idx,
      a: nodesById[e.from],
      b: nodesById[e.to],
      weight: Number(e.weight || 1.5),
      phase: rand()
    }));

  // Adjacency for metrics
  const adjSets = Array.from({ length: N }, () => new Set());
  edges.forEach(e => {
    e.a.outDeg += 1;
    e.b.inDeg += 1;
    e.a.wDeg += e.weight;
    e.b.wDeg += e.weight;
    if (e.a.idx !== e.b.idx) {
      adjSets[e.a.idx].add(e.b.idx);
      adjSets[e.b.idx].add(e.a.idx);
    }
  });

  let maxDeg = 1, maxWDeg = 1;
  nodes.forEach(n => {
    n.deg = n.inDeg + n.outDeg;
    if (n.deg > maxDeg) maxDeg = n.deg;
    if (n.wDeg > maxWDeg) maxWDeg = n.wDeg;
  });

  nodes.forEach(n => {
    n.centrality = 0.55 * (n.deg / maxDeg) + 0.45 * (n.wDeg / maxWDeg);
    // 2-hop reach
    const seen = new Set([n.idx]);
    adjSets[n.idx].forEach(nb => {
      seen.add(nb);
      adjSets[nb].forEach(nb2 => seen.add(nb2));
    });
    n.twoHop = Math.max(0, seen.size - 1);
    // Local clustering coefficient (undirected)
    const nbs = Array.from(adjSets[n.idx]);
    const k = nbs.length;
    if (k < 2) {
      n.clustering = 0;
    } else {
      let tri = 0;
      for (let i = 0; i < k; i++) {
        for (let j = i + 1; j < k; j++) {
          if (adjSets[nbs[i]].has(nbs[j])) tri++;
        }
      }
      n.clustering = (2 * tri) / (k * (k - 1));
    }
    // 3D sphere radius
    n.radius3d = Math.max(9.5, Math.min(26, 8.5 + n.baseR * 0.13 + n.centrality * 7.5));
  });

  // Track sector anchor on a 3D helix/sphere from average track ID
  nodes.forEach(n => {
    const tList = (n.tracks || []).map(s => parseInt(s, 10)).filter(v => !Number.isNaN(v));
    if (tList.length > 0) {
      const avgT = tList.reduce((s, v) => s + v, 0) / tList.length; // 1..30
      const u = (avgT - 1) / 29; // 0..1
      const theta = u * Math.PI * 2 * 1.35 + (n.idx % 3) * 0.18;
      const phi = (u - 0.5) * Math.PI * 0.78;
      const R = 290;
      n.sectorX = R * Math.cos(phi) * Math.cos(theta);
      n.sectorY = R * Math.sin(phi) * 0.85;
      n.sectorZ = R * Math.cos(phi) * Math.sin(theta);
    } else {
      n.sectorX = 0; n.sectorY = 0; n.sectorZ = 0;
    }
  });

  // Shared-track pairs (deduplicated)
  const sharedPairs = [];
  const sharedByNode = Array.from({ length: N }, () => []);
  for (let i = 0; i < N; i++) {
    const ti = nodes[i].tracks || [];
    if (!ti.length) continue;
    const setI = new Set(ti);
    for (let j = i + 1; j < N; j++) {
      const tj = nodes[j].tracks || [];
      if (!tj.length) continue;
      const common = [];
      for (const t of tj) {
        if (setI.has(t)) common.push(t);
      }
      if (common.length) {
        const pair = { a: nodes[i], b: nodes[j], tracks: common, strength: Math.min(2.2, 0.75 + common.length * 0.55) };
        sharedPairs.push(pair);
        sharedByNode[i].push({ peer: nodes[j], tracks: common });
        sharedByNode[j].push({ peer: nodes[i], tracks: common });
      }
    }
  }

  // Hierarchy pairs (child -> parent)
  const hierarchyPairs = [];
  const childrenMap = new Map();
  nodes.forEach(n => {
    if (n.parent && nodesById[n.parent]) {
      const p = nodesById[n.parent];
      hierarchyPairs.push({ child: n, parent: p });
      if (!childrenMap.has(p.id)) childrenMap.set(p.id, []);
      childrenMap.get(p.id).push(n);
    }
  });

  // Precompute parent subtrees for cluster shells
  const clusterGroups = [];
  childrenMap.forEach((kids, pid) => {
    const root = nodesById[pid];
    const members = [root];
    const stack = [...kids];
    const seen = new Set([pid]);
    while (stack.length) {
      const cur = stack.pop();
      if (seen.has(cur.id)) continue;
      seen.add(cur.id);
      members.push(cur);
      const subKids = childrenMap.get(cur.id);
      if (subKids) subKids.forEach(k => stack.push(k));
    }
    if (members.length >= 2) {
      clusterGroups.push({ root, members, layer: root.layer });
    }
  });

  // Hub sets
  const topHubs = [...nodes].sort((a, b) => b.deg - a.deg || b.wDeg - a.wDeg).slice(0, 6);
  const topHubIds = new Set(topHubs.map(h => h.id));
  const labelHubIds = new Set(
    [...nodes].sort((a, b) => b.centrality - a.centrality).slice(0, 8).map(n => n.id)
  );

  // ---------------- Color Helpers ----------------
  function hexToRgb(hex) {
    const h = String(hex || "#888888").replace("#", "");
    const full = h.length === 3 ? h.split("").map(c => c + c).join("") : h;
    const v = parseInt(full, 16);
    return { r: (v >> 16) & 255, g: (v >> 8) & 255, b: v & 255 };
  }
  function mixRgb(c1, c2, t) {
    return {
      r: Math.round(c1.r + (c2.r - c1.r) * t),
      g: Math.round(c1.g + (c2.g - c1.g) * t),
      b: Math.round(c1.b + (c2.b - c1.b) * t)
    };
  }
  function rgbStr(c, a = 1) {
    return `rgba(${c.r},${c.g},${c.b},${a})`;
  }
  function spherePalette(n) {
    const ls = DATA.layers[n.layer] || { fill: "#94a3b8", stroke: "#475569", text: "#0f172a" };
    const fill = hexToRgb(n.fill || ls.fill);
    const stroke = hexToRgb(n.stroke || ls.stroke);
    const white = { r: 255, g: 255, b: 255 };
    const black = { r: 8, g: 12, b: 20 };
    if (n.layer === "dark") {
      return {
        hi: { r: 100, g: 116, b: 139 },
        mid: { r: 30, g: 37, b: 50 },
        lo: { r: 8, g: 11, b: 18 },
        rim: state.theme === "dark" ? { r: 148, g: 163, b: 184 } : { r: 15, g: 23, b: 42 },
        glow: { r: 125, g: 211, b: 252 }
      };
    }
    if (state.theme === "dark") {
      const base = mixRgb(fill, stroke, 0.35);
      return {
        hi: mixRgb(fill, white, 0.55),
        mid: base,
        lo: mixRgb(stroke, black, 0.45),
        rim: mixRgb(fill, stroke, 0.15),
        glow: stroke
      };
    }
    return {
      hi: mixRgb(fill, white, 0.65),
      mid: fill,
      lo: mixRgb(stroke, fill, 0.25),
      rim: stroke,
      glow: stroke
    };
  }

  // ---------------- Telemetry ----------------
  const telemetry = {
    stress: 0,
    avgLen: 0,
    pinnedCount: 0
  };

  function nodeSphereRadius(n) {
    if (state.sizeByDeg) return n.radius3d;
    return 13.5;
  }

  // ---------------- 3D Force Simulation ----------------
  let dragNode = null;

  function stepPhysics(dt) {
    const p = state.params;
    const damp = p.damping;
    const soft2 = 720; // softening squared
    const repStrength = 17200 * p.repulsion;
    const springK = 0.048 * p.spring;
    const targetBase = 132;
    const crit = p.criteria;

    // Reset forces
    for (let i = 0; i < N; i++) {
      const n = nodes[i];
      n.fx = 0; n.fy = 0; n.fz = 0;
    }

    // 1. All-pairs repulsion (clamped dist >= 12)
    for (let i = 0; i < N; i++) {
      const a = nodes[i];
      for (let j = i + 1; j < N; j++) {
        const b = nodes[j];
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        let dz = b.z - a.z;
        let d2 = dx * dx + dy * dy + dz * dz;
        if (d2 < 144) {
          dx = (dx || 0.31) + ((i + j) % 2 ? 0.4 : -0.4);
          dy = (dy || -0.27);
          dz = (dz || 0.29);
          d2 = dx * dx + dy * dy + dz * dz;
          if (d2 < 144) d2 = 144;
        }
        const d = Math.sqrt(d2);
        const degBoost = 1 + 0.08 * (a.deg + b.deg);
        const f = (repStrength * degBoost) / (d2 + soft2);
        const fx = (dx / d) * f;
        const fy = (dy / d) * f;
        const fz = (dz / d) * f;
        a.fx -= fx; a.fy -= fy; a.fz -= fz;
        b.fx += fx; b.fy += fy; b.fz += fz;
      }
    }

    // 2. Hooke springs along structural edges
    let stressSum = 0;
    let lenSum = 0;
    for (let i = 0; i < edges.length; i++) {
      const e = edges[i];
      const a = e.a, b = e.b;
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dz = b.z - a.z;
      const d = Math.max(12, Math.sqrt(dx * dx + dy * dy + dz * dz));
      const ideal = targetBase + (a.radius3d + b.radius3d) * 0.9 - Math.min(28, e.weight * 8);
      const disp = d - ideal;
      const f = springK * (0.65 + e.weight * 0.32) * disp;
      const fx = (dx / d) * f;
      const fy = (dy / d) * f;
      const fz = (dz / d) * f;
      a.fx += fx; a.fy += fy; a.fz += fz;
      b.fx -= fx; b.fy -= fy; b.fz -= fz;
      const normDisp = disp / Math.max(40, ideal);
      stressSum += normDisp * normDisp;
      lenSum += d;
    }
    telemetry.stress = edges.length ? stressSum / edges.length : 0;
    telemetry.avgLen = edges.length ? lenSum / edges.length : 0;

    // 3. Hierarchy parent-child coupling
    if (p.hierarchy > 0.001) {
      const hk = 0.032 * p.hierarchy;
      for (let i = 0; i < hierarchyPairs.length; i++) {
        const hp = hierarchyPairs[i];
        const a = hp.child, b = hp.parent;
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const dz = b.z - a.z;
        const d = Math.max(12, Math.sqrt(dx * dx + dy * dy + dz * dz));
        const ideal = 82;
        const f = hk * (d - ideal);
        const fx = (dx / d) * f;
        const fy = (dy / d) * f;
        const fz = (dz / d) * f;
        a.fx += fx; a.fy += fy; a.fz += fz;
        b.fx -= fx * 0.4; b.fy -= fy * 0.4; b.fz -= fz * 0.4;
      }
    }

    // 4. Shared-track affinity coupling
    const modeTrackBoost = state.mode === "tracks" ? 1.0 + crit * 1.4 : 1.0;
    const tk = 0.0052 * p.trackPull * modeTrackBoost;
    if (tk > 0.0001) {
      for (let i = 0; i < sharedPairs.length; i++) {
        const sp = sharedPairs[i];
        const a = sp.a, b = sp.b;
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const dz = b.z - a.z;
        const d = Math.max(12, Math.sqrt(dx * dx + dy * dy + dz * dz));
        if (d > 115) {
          const f = tk * sp.strength * (d - 115);
          const fx = (dx / d) * f;
          const fy = (dy / d) * f;
          const fz = (dz / d) * f;
          a.fx += fx; a.fy += fy; a.fz += fz;
          b.fx -= fx; b.fy -= fy; b.fz -= fz;
        }
      }
    }

    // 5. Gentle centering + Spatial criterion force
    for (let i = 0; i < N; i++) {
      const n = nodes[i];
      // Gentle origin gravity
      n.fx += -n.x * 0.0085;
      n.fy += -n.y * 0.0085;
      n.fz += -n.z * 0.0085;

      if (crit > 0.001) {
        if (state.mode === "connectivity") {
          // Pull high-centrality hubs toward the core, let leaves drift outward
          const kHub = 0.042 * crit * n.centrality;
          n.fx += -n.x * kHub;
          n.fy += -n.y * kHub;
          n.fz += -n.z * kHub;
          const d = Math.max(12, Math.sqrt(n.x * n.x + n.y * n.y + n.z * n.z));
          const targetR = 75 + 295 * (1 - n.centrality);
          if (n.centrality < 0.25 && d < targetR) {
            const push = 0.025 * crit * (targetR - d);
            n.fx += (n.x / d) * push;
            n.fy += (n.y / d) * push;
            n.fz += (n.z / d) * push;
          }
        } else if (state.mode === "layers") {
          const targetY = LAYER_Y[n.layer] !== undefined ? LAYER_Y[n.layer] : 0;
          n.fy += (targetY - n.y) * (0.095 * crit);
        } else if (state.mode === "shells") {
          const targetR = 55 + 315 * (1 - n.centrality);
          const d = Math.max(12, Math.sqrt(n.x * n.x + n.y * n.y + n.z * n.z));
          const fRad = 0.088 * crit * (targetR - d);
          n.fx += (n.x / d) * fRad;
          n.fy += (n.y / d) * fRad;
          n.fz += (n.z / d) * fRad;
        } else if (state.mode === "relief2d") {
          const kXY = 0.115 * crit;
          const kZ = 0.085 * crit;
          n.fx += (n.home2dX - n.x) * kXY;
          n.fy += (n.home2dY - n.y) * kXY;
          n.fz += (n.home2dZ - n.z) * kZ;
        } else if (state.mode === "tracks") {
          if ((n.tracks || []).length > 0) {
            const kS = 0.036 * crit;
            n.fx += (n.sectorX - n.x) * kS;
            n.fy += (n.sectorY - n.y) * kS;
            n.fz += (n.sectorZ - n.z) * kS;
          }
        } else if (state.mode === "timeline") {
          const targetY = (LAYER_Y[n.layer] !== undefined ? LAYER_Y[n.layer] : 0) * 0.42;
          n.fx += (n.timelineX - n.x) * (0.24 * crit);
          n.fy += (targetY - n.y) * (0.048 * crit);
        }
      }
    }

    // 6. Integrate with hard clamps (never explodes)
    const maxForce = 42;
    const maxVel = 22;
    const maxBound = 920;
    let pinnedCount = 0;
    for (let i = 0; i < N; i++) {
      const n = nodes[i];
      if (n.pinned) pinnedCount++;
      if (n.pinned || n === dragNode) {
        n.vx = 0; n.vy = 0; n.vz = 0;
        continue;
      }
      const fMag = Math.sqrt(n.fx * n.fx + n.fy * n.fy + n.fz * n.fz);
      if (fMag > maxForce) {
        const s = maxForce / fMag;
        n.fx *= s; n.fy *= s; n.fz *= s;
      }
      n.vx = (n.vx + n.fx * dt) * damp;
      n.vy = (n.vy + n.fy * dt) * damp;
      n.vz = (n.vz + n.fz * dt) * damp;
      const vMag = Math.sqrt(n.vx * n.vx + n.vy * n.vy + n.vz * n.vz);
      if (vMag > maxVel) {
        const s = maxVel / vMag;
        n.vx *= s; n.vy *= s; n.vz *= s;
      }
      n.x += n.vx * dt;
      n.y += n.vy * dt;
      n.z += n.vz * dt;
      const rMag = Math.sqrt(n.x * n.x + n.y * n.y + n.z * n.z);
      if (rMag > maxBound) {
        const s = maxBound / rMag;
        n.x *= s; n.y *= s; n.z *= s;
        n.vx *= 0.4; n.vy *= 0.4; n.vz *= 0.4;
      }
    }
    telemetry.pinnedCount = pinnedCount;
  }

  function shakeNodes() {
    for (let i = 0; i < N; i++) {
      const n = nodes[i];
      if (n.pinned) continue;
      n.vx += (Math.random() - 0.5) * 26;
      n.vy += (Math.random() - 0.5) * 26;
      n.vz += (Math.random() - 0.5) * 26;
    }
  }

  // Pre-warm physics so initial view is balanced immediately
  const preWarmSteps = state.mode === "timeline" ? 260 : 180;
  for (let i = 0; i < preWarmSteps; i++) stepPhysics(0.85);

  // ---------------- Camera Projection ----------------
  const stage = document.getElementById("stage");
  const canvas = document.getElementById("scene");
  const ctx = canvas.getContext("2d");
  let viewW = 800, viewH = 600, dpr = 1;
  let canvasReady = false;

  function resizeCanvas() {
    const rect = stage.getBoundingClientRect();
    viewW = Math.max(200, rect.width);
    viewH = Math.max(200, rect.height);
    dpr = Math.min(2, window.devicePixelRatio || 1);
    const nw = Math.round(viewW * dpr);
    const nh = Math.round(viewH * dpr);
    if (canvas.width !== nw || canvas.height !== nh) {
      canvas.width = nw;
      canvas.height = nh;
      canvas.style.width = `${viewW}px`;
      canvas.style.height = `${viewH}px`;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (canvasReady) drawScene();
  }
  resizeCanvas();
  window.addEventListener("resize", resizeCanvas);
  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(resizeCanvas).observe(stage);
  }

  function projectPoint(wx, wy, wz) {
    const rx = wx - cam.targetX;
    const ry = wy - cam.targetY;
    const rz = wz - cam.targetZ;

    const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
    const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);

    // Yaw around Y axis
    const x1 = rx * cy - rz * sy;
    const z1 = rx * sy + rz * cy;
    // Pitch around X axis
    const y2 = ry * cp - z1 * sp;
    const z2 = ry * sp + z1 * cp + cam.dist;

    if (z2 <= 40) return null;
    const pScale = cam.fov / z2;
    return {
      sx: viewW * 0.5 + cam.panX + x1 * pScale,
      sy: viewH * 0.5 + cam.panY + y2 * pScale,
      sz: z2,
      pScale
    };
  }

  function cameraBasis() {
    const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
    const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    // Screen right & down vectors in world space
    return {
      right: { x: cy, y: 0, z: -sy },
      down: { x: -sp * sy, y: cp, z: -sp * cy }
    };
  }

  function resetCamera() {
    cam.goalTX = 0; cam.goalTY = 0; cam.goalTZ = 0;
    cam.targetX = 0; cam.targetY = 0; cam.targetZ = 0;
    cam.panX = 0; cam.panY = 0;
    if (state.mode === "timeline") {
      cam.yaw = 0.14; cam.pitch = 0.16; cam.dist = 1120;
    } else if (state.mode === "relief2d") {
      cam.yaw = 0.22; cam.pitch = 0.14; cam.dist = 960;
    } else if (state.mode === "layers") {
      cam.yaw = 0.42; cam.pitch = 0.20; cam.dist = 960;
    } else {
      cam.yaw = 0.48; cam.pitch = 0.28; cam.dist = 840;
    }
  }

  // ---------------- Filtering & Focus ----------------
  function matchesSearch(n) {
    if (!state.search) return true;
    const q = state.search.toLowerCase();
    const hay = [n.id, tr(n.label), tr(n.sub), tr(n.desc), ...(n.tracks || [])].join(" ").toLowerCase();
    return hay.includes(q);
  }

  function focusSets() {
    const fid = state.hoverId || state.selectedId;
    if (!fid || !nodesById[fid]) return null;
    const relNodes = new Set([fid]);
    const relEdges = new Set();
    edges.forEach(e => {
      if (e.from === fid || e.to === fid) {
        relEdges.add(e.idx);
        relNodes.add(e.from);
        relNodes.add(e.to);
      }
    });
    return { fid, relNodes, relEdges };
  }

  function nodeInTime(n) {
    return n.year <= state.yearCutoff;
  }

  function nodeDimmed(n, focus) {
    if (!nodeInTime(n)) return true;
    const layerOk = state.activeLayer === "all" || n.layer === state.activeLayer;
    const searchOk = matchesSearch(n);
    const focusOk = !focus || focus.relNodes.has(n.id);
    return !(layerOk && searchOk && focusOk);
  }

  // ---------------- Render Scene ----------------
  let timeSec = 0;

  function drawGuides() {
    const isDark = state.theme === "dark";
    const guideStroke = isDark ? "rgba(148,163,184,0.16)" : "rgba(51,65,85,0.14)";
    const textCol = isDark ? "rgba(148,163,184,0.62)" : "rgba(71,85,105,0.68)";
    ctx.save();
    ctx.lineWidth = 1;
    ctx.strokeStyle = guideStroke;

    if (state.mode === "shells") {
      [110, 215, 325].forEach(R => {
        ctx.beginPath();
        let started = false;
        for (let s = 0; s <= 48; s++) {
          const ang = (s / 48) * Math.PI * 2;
          const pr = projectPoint(Math.cos(ang) * R, 0, Math.sin(ang) * R);
          if (!pr) continue;
          if (!started) { ctx.moveTo(pr.sx, pr.sy); started = true; }
          else ctx.lineTo(pr.sx, pr.sy);
        }
        ctx.stroke();

        ctx.beginPath();
        started = false;
        for (let s = 0; s <= 48; s++) {
          const ang = (s / 48) * Math.PI * 2;
          const pr = projectPoint(Math.cos(ang) * R, Math.sin(ang) * R, 0);
          if (!pr) continue;
          if (!started) { ctx.moveTo(pr.sx, pr.sy); started = true; }
          else ctx.lineTo(pr.sx, pr.sy);
        }
        ctx.stroke();
      });
    } else if (state.mode === "layers") {
      ctx.font = "600 10.5px Segoe UI, system-ui, sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      const strata = [
        { key: "layer1", y: LAYER_Y.layer1 },
        { key: "layer2", y: LAYER_Y.layer2 },
        { key: "seed", y: LAYER_Y.seed },
        { key: "layer3", y: LAYER_Y.layer3 },
        { key: "layer4", y: LAYER_Y.layer4 }
      ];
      strata.forEach(st => {
        const ls = DATA.layers[st.key];
        if (!ls) return;
        const R = 365;
        ctx.strokeStyle = isDark ? "rgba(148,163,184,0.12)" : "rgba(71,85,105,0.11)";
        ctx.beginPath();
        let started = false;
        for (let s = 0; s <= 40; s++) {
          const ang = (s / 40) * Math.PI * 2;
          const pr = projectPoint(Math.cos(ang) * R, st.y, Math.sin(ang) * R);
          if (!pr) continue;
          if (!started) { ctx.moveTo(pr.sx, pr.sy); started = true; }
          else ctx.lineTo(pr.sx, pr.sy);
        }
        ctx.stroke();
        const lp = projectPoint(-R - 14, st.y, 0);
        if (lp) {
          ctx.fillStyle = textCol;
          ctx.fillText(tr(ls.name).split("—")[0].trim(), lp.sx, lp.sy);
        }
      });
    } else if (state.mode === "timeline") {
      const railY = 265;
      const railStart = projectPoint(-435, railY, 0);
      const railEnd = projectPoint(445, railY, 0);

      // Vertical translucent Y-Z year slice rings & ticks
      ctx.font = "700 11px Segoe UI, system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      MILESTONE_YEARS.forEach(yr => {
        const yx = YEAR_X[yr];
        const active = yr <= state.yearCutoff;
        const ringAlpha = active ? (isDark ? 0.14 : 0.13) : (isDark ? 0.04 : 0.04);
        ctx.strokeStyle = active
          ? (isDark ? `rgba(56,189,248,${ringAlpha})` : `rgba(37,99,235,${ringAlpha})`)
          : (isDark ? `rgba(148,163,184,${ringAlpha})` : `rgba(71,85,105,${ringAlpha})`);
        ctx.lineWidth = yr === state.yearCutoff && state.yearCutoff < MAX_YEAR ? 1.5 : 1;
        ctx.beginPath();
        let started = false;
        const R = 165;
        for (let s = 0; s <= 36; s++) {
          const ang = (s / 36) * Math.PI * 2;
          const pr = projectPoint(yx, Math.cos(ang) * R, Math.sin(ang) * R);
          if (!pr) continue;
          if (!started) { ctx.moveTo(pr.sx, pr.sy); started = true; }
          else ctx.lineTo(pr.sx, pr.sy);
        }
        ctx.stroke();

        // Subtle vertical tick down to rail
        const topTick = projectPoint(yx, railY - 12, 0);
        const botTick = projectPoint(yx, railY + 9, 0);
        if (topTick && botTick) {
          ctx.strokeStyle = active
            ? (isDark ? "rgba(125,211,252,0.58)" : "rgba(37,99,235,0.55)")
            : (isDark ? "rgba(148,163,184,0.22)" : "rgba(100,116,139,0.22)");
          ctx.lineWidth = 1.4;
          ctx.beginPath();
          ctx.moveTo(topTick.sx, topTick.sy);
          ctx.lineTo(botTick.sx, botTick.sy);
          ctx.stroke();
        }
        // Year label below rail
        const lblPt = projectPoint(yx, railY + 15, 0);
        if (lblPt) {
          ctx.fillStyle = active
            ? (isDark ? "rgba(226,232,240,0.92)" : "rgba(15,23,42,0.88)")
            : (isDark ? "rgba(148,163,184,0.34)" : "rgba(100,116,139,0.36)");
          ctx.fillText(String(yr), lblPt.sx, lblPt.sy);
        }
      });

      // Horizontal 3D time spine rail (solid for consecutive years, dashed for multi-year jump)
      if (railStart) {
        const firstPt = projectPoint(YEAR_X[MIN_YEAR], railY, 0);
        if (firstPt) {
          ctx.strokeStyle = isDark ? "rgba(56,189,248,0.48)" : "rgba(37,99,235,0.45)";
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.moveTo(railStart.sx, railStart.sy);
          ctx.lineTo(firstPt.sx, firstPt.sy);
          ctx.stroke();
        }
      }
      yearSegs.forEach(seg => {
        const p0 = projectPoint(YEAR_X[seg.from], railY, 0);
        const p1 = projectPoint(YEAR_X[seg.to], railY, 0);
        if (!p0 || !p1) return;
        const active = seg.to <= state.yearCutoff;
        ctx.strokeStyle = active
          ? (isDark ? "rgba(56,189,248,0.58)" : "rgba(37,99,235,0.52)")
          : (isDark ? "rgba(148,163,184,0.22)" : "rgba(100,116,139,0.22)");
        ctx.lineWidth = seg.isJump ? 1.5 : 1.8;
        ctx.setLineDash(seg.isJump ? [4, 5] : []);
        ctx.beginPath();
        ctx.moveTo(p0.sx, p0.sy);
        ctx.lineTo(p1.sx, p1.sy);
        ctx.stroke();
        ctx.setLineDash([]);
        if (seg.isJump) {
          const mx = (p0.sx + p1.sx) * 0.5;
          const my = (p0.sy + p1.sy) * 0.5 - 16;
          ctx.fillStyle = isDark ? "rgba(148,163,184,0.78)" : "rgba(71,85,105,0.82)";
          ctx.font = "700 11px Segoe UI, system-ui, sans-serif";
          ctx.fillText("···", mx, my);
          ctx.font = "700 11px Segoe UI, system-ui, sans-serif";
        }
      });
      if (railEnd) {
        const lastPt = projectPoint(YEAR_X[MAX_YEAR], railY, 0);
        if (lastPt) {
          const active = MAX_YEAR <= state.yearCutoff;
          const col = active
            ? (isDark ? "rgba(56,189,248,0.62)" : "rgba(37,99,235,0.56)")
            : (isDark ? "rgba(148,163,184,0.24)" : "rgba(100,116,139,0.24)");
          ctx.strokeStyle = col;
          ctx.fillStyle = col;
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.moveTo(lastPt.sx, lastPt.sy);
          ctx.lineTo(railEnd.sx, railEnd.sy);
          ctx.stroke();
          const dx = railEnd.sx - lastPt.sx;
          const dy = railEnd.sy - lastPt.sy;
          const dd = Math.hypot(dx, dy) || 1;
          const ux = dx / dd, uy = dy / dd;
          const ah = 8.5, aw = 4.5;
          ctx.beginPath();
          ctx.moveTo(railEnd.sx, railEnd.sy);
          ctx.lineTo(railEnd.sx - ux * ah - uy * aw, railEnd.sy - uy * ah + ux * aw);
          ctx.lineTo(railEnd.sx - ux * ah + uy * aw, railEnd.sy - uy * ah - ux * aw);
          ctx.closePath();
          ctx.fill();
        }
      }
    }
    ctx.restore();
  }

  function drawScene() {
    ctx.clearRect(0, 0, viewW, viewH);
    const isDark = state.theme === "dark";
    const focus = focusSets();

    // Project all nodes
    for (let i = 0; i < N; i++) {
      const n = nodes[i];
      const pr = projectPoint(n.x, n.y, n.z);
      if (!pr) {
        n.visible = false;
        continue;
      }
      n.visible = true;
      n.sx = pr.sx;
      n.sy = pr.sy;
      n.sz = pr.sz;
      n.pScale = pr.pScale;
      n.pr = Math.max(4.5, nodeSphereRadius(n) * pr.pScale);
    }

    drawGuides();

    // Translucent 3D cluster shells for parent groups
    if (state.showShells) {
      ctx.save();
      clusterGroups.forEach(g => {
        if (!g.root.visible) return;
        let cx = 0, cy = 0, cz = 0;
        g.members.forEach(m => { cx += m.x; cy += m.y; cz += m.z; });
        cx /= g.members.length; cy /= g.members.length; cz /= g.members.length;
        let maxR = 24;
        g.members.forEach(m => {
          const d = Math.hypot(m.x - cx, m.y - cy, m.z - cz) + nodeSphereRadius(m) + 18;
          if (d > maxR) maxR = d;
        });
        const pc = projectPoint(cx, cy, cz);
        if (!pc) return;
        const sr = maxR * pc.pScale;
        const ls = DATA.layers[g.layer] || { stroke: "#64748b" };
        const rgb = hexToRgb(ls.stroke);
        const dim = state.activeLayer !== "all" && g.layer !== state.activeLayer;
        const alpha = dim ? 0.02 : (isDark ? 0.065 : 0.055);
        const grad = ctx.createRadialGradient(pc.sx, pc.sy, sr * 0.15, pc.sx, pc.sy, sr);
        grad.addColorStop(0, rgbStr(rgb, alpha * 0.4));
        grad.addColorStop(0.85, rgbStr(rgb, alpha * 1.1));
        grad.addColorStop(1, rgbStr(rgb, 0));
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(pc.sx, pc.sy, sr, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = rgbStr(rgb, dim ? 0.04 : (isDark ? 0.22 : 0.18));
        ctx.setLineDash([4, 5]);
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(pc.sx, pc.sy, sr * 0.94, 0, Math.PI * 2);
        ctx.stroke();
        ctx.setLineDash([]);
      });
      ctx.restore();
    }

    // Optional shared-track dashed filaments
    if (state.showTrackLines) {
      ctx.save();
      ctx.setLineDash([3, 5]);
      for (let i = 0; i < sharedPairs.length; i++) {
        const sp = sharedPairs[i];
        const a = sp.a, b = sp.b;
        if (!a.visible || !b.visible) continue;
        const dim = focus ? !(focus.relNodes.has(a.id) && focus.relNodes.has(b.id)) : false;
        const timeDim = !nodeInTime(a) || !nodeInTime(b);
        const layerDim = state.activeLayer !== "all" && a.layer !== state.activeLayer && b.layer !== state.activeLayer;
        const alpha = (dim || layerDim || timeDim) ? 0.02 : (isDark ? 0.16 : 0.18);
        ctx.strokeStyle = isDark ? `rgba(251,191,36,${alpha})` : `rgba(217,119,6,${alpha})`;
        ctx.lineWidth = 1 + Math.min(1, (sp.tracks.length - 1) * 0.35);
        ctx.beginPath();
        ctx.moveTo(a.sx, a.sy);
        ctx.lineTo(b.sx, b.sy);
        ctx.stroke();
      }
      ctx.setLineDash([]);
      ctx.restore();
    }

    // Structural edges sorted back-to-front by midpoint depth
    const sortedEdges = edges
      .filter(e => e.a.visible && e.b.visible)
      .sort((u, v) => (v.a.sz + v.b.sz) - (u.a.sz + u.b.sz));

    for (let i = 0; i < sortedEdges.length; i++) {
      const e = sortedEdges[i];
      const a = e.a, b = e.b;
      const midZ = (a.sz + b.sz) * 0.5;
      const fog = Math.max(0.22, Math.min(1, 1.28 - (midZ - 480) / 1080));
      const isHi = !!(focus && focus.relEdges.has(e.idx));
      const inTime = nodeInTime(a) && nodeInTime(b);
      const layerOk = state.activeLayer === "all" || a.layer === state.activeLayer || b.layer === state.activeLayer;
      const searchOk = !state.search || matchesSearch(a) || matchesSearch(b);
      const dimmed = (!inTime || !layerOk || !searchOk || (focus && !isHi));

      const baseRgb = e.color
        ? hexToRgb(e.color)
        : (isDark ? { r: 148, g: 163, b: 184 } : { r: 51, g: 65, b: 85 });
      const alpha = !inTime
        ? (isHi ? 0.25 : 0.04)
        : (isHi ? 0.96 : (dimmed ? 0.055 : (isDark ? 0.42 : 0.46) * fog));
      const lw = isHi ? 2.4 : Math.max(0.85, Math.min(2.2, e.weight * 0.72 * fog));

      const dx = b.sx - a.sx;
      const dy = b.sy - a.sy;
      const d = Math.hypot(dx, dy);
      if (d < 4) continue;
      const ux = dx / d, uy = dy / d;
      const x1 = a.sx + ux * a.pr;
      const y1 = a.sy + uy * a.pr;
      const x2 = b.sx - ux * (b.pr + 2);
      const y2 = b.sy - uy * (b.pr + 2);

      ctx.save();
      ctx.strokeStyle = isHi && !e.color
        ? (isDark ? "rgba(56,189,248,0.95)" : "rgba(37,99,235,0.92)")
        : rgbStr(baseRgb, alpha);
      ctx.lineWidth = lw;
      if (e.dashed) ctx.setLineDash([4, 4]);
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
      ctx.setLineDash([]);

      // Directional arrowhead near target sphere
      if (!dimmed && d > a.pr + b.pr + 12) {
        const ah = isHi ? 8.5 : Math.max(4.5, 6.2 * fog);
        const aw = ah * 0.56;
        ctx.fillStyle = ctx.strokeStyle;
        ctx.beginPath();
        ctx.moveTo(x2, y2);
        ctx.lineTo(x2 - ux * ah - uy * aw, y2 - uy * ah + ux * aw);
        ctx.lineTo(x2 - ux * ah + uy * aw, y2 - uy * ah - ux * aw);
        ctx.closePath();
        ctx.fill();

        if (e.both) {
          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x1 + ux * ah - uy * aw, y1 + uy * ah + ux * aw);
          ctx.lineTo(x1 + ux * ah + uy * aw, y1 + uy * ah - ux * aw);
          ctx.closePath();
          ctx.fill();
        }
      }

      // Optional directional flow pulse
      if (state.showPulses && !dimmed && d > a.pr + b.pr + 16) {
        const t = (e.phase + timeSec * (isHi ? 0.42 : 0.22)) % 1;
        const px = x1 + (x2 - x1) * t;
        const py = y1 + (y2 - y1) * t;
        const pr = isHi ? 3.2 : Math.max(1.5, 2.2 * fog);
        ctx.fillStyle = isHi
          ? (isDark ? "#7dd3fc" : "#2563eb")
          : rgbStr(baseRgb, Math.min(0.9, alpha * 1.9));
        ctx.beginPath();
        ctx.arc(px, py, pr, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    // Nodes sorted back-to-front (Painter's algorithm)
    const sortedNodes = nodes.filter(n => n.visible).sort((a, b) => b.sz - a.sz);

    // Draw spheres first
    for (let i = 0; i < sortedNodes.length; i++) {
      const n = sortedNodes[i];
      const pal = spherePalette(n);
      const dimmed = nodeDimmed(n, focus);
      const inTime = nodeInTime(n);
      const isSel = n.id === state.selectedId;
      const isHov = n.id === state.hoverId;
      const fog = Math.max(0.32, Math.min(1, 1.32 - (n.sz - 460) / 1100));
      const alpha = (isSel || isHov) ? (inTime ? 1 : 0.65) : (!inTime ? 0.055 : (dimmed ? 0.14 : fog));

      ctx.save();
      ctx.globalAlpha = alpha;

      // Halo glow for selected / hovered / dark horizon / top hubs
      if (isSel || isHov || (!dimmed && (n.layer === "dark" || n.layer === "seed"))) {
        const gR = n.pr * (isSel || isHov ? 2.15 : 1.75);
        const halo = ctx.createRadialGradient(n.sx, n.sy, n.pr * 0.6, n.sx, n.sy, gR);
        const gCol = (isSel || isHov)
          ? (isDark ? { r: 56, g: 189, b: 248 } : { r: 37, g: 99, b: 235 })
          : pal.glow;
        halo.addColorStop(0, rgbStr(gCol, isSel || isHov ? 0.45 : 0.22));
        halo.addColorStop(1, rgbStr(gCol, 0));
        ctx.fillStyle = halo;
        ctx.beginPath();
        ctx.arc(n.sx, n.sy, gR, 0, Math.PI * 2);
        ctx.fill();
      }

      // 3D radial-shaded sphere
      const lx = n.sx - n.pr * 0.34;
      const ly = n.sy - n.pr * 0.34;
      const grad = ctx.createRadialGradient(lx, ly, n.pr * 0.08, n.sx, n.sy, n.pr);
      grad.addColorStop(0, rgbStr(pal.hi, 1));
      grad.addColorStop(0.52, rgbStr(pal.mid, 1));
      grad.addColorStop(1, rgbStr(pal.lo, 1));
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(n.sx, n.sy, n.pr, 0, Math.PI * 2);
      ctx.fill();

      // Rim border
      ctx.strokeStyle = (isSel || isHov)
        ? (isDark ? "#7dd3fc" : "#1d4ed8")
        : rgbStr(pal.rim, 0.88);
      ctx.lineWidth = (isSel || isHov) ? 2.6 : 1.3;
      if (n.dashed) ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.arc(n.sx, n.sy, n.pr, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);

      // Iconic badges
      if (n.badge === "forbidden") {
        const br = n.pr * 0.86;
        const dd = br * 0.707;
        ctx.strokeStyle = "rgba(239,68,68,0.88)";
        ctx.lineWidth = Math.max(1.8, n.pr * 0.14);
        ctx.beginPath();
        ctx.arc(n.sx, n.sy, br, 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(n.sx - dd, n.sy - dd);
        ctx.lineTo(n.sx + dd, n.sy + dd);
        ctx.stroke();
      } else if (n.badge === "question") {
        ctx.font = `800 ${Math.max(11, n.pr * 0.95).toFixed(1)}px Segoe UI, sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillStyle = "#facc15";
        ctx.fillText("?", n.sx - n.pr * 0.62, n.sy + n.pr * 0.68);
      } else if (n.badge === "check") {
        ctx.strokeStyle = "#22c55e";
        ctx.lineWidth = Math.max(2, n.pr * 0.16);
        ctx.beginPath();
        ctx.moveTo(n.sx - n.pr * 0.4, n.sy);
        ctx.lineTo(n.sx - n.pr * 0.1, n.sy + n.pr * 0.35);
        ctx.lineTo(n.sx + n.pr * 0.45, n.sy - n.pr * 0.35);
        ctx.stroke();
      }

      // Pin marker dot
      if (n.pinned) {
        ctx.fillStyle = "#fbbf24";
        ctx.strokeStyle = "#1f1600";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(n.sx + n.pr * 0.68, n.sy - n.pr * 0.68, 3.6, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
      }

      ctx.restore();
    }

    // Draw crisp readable labels above spheres (priority front-to-back with overlap suppression)
    if (state.labelMode !== "off") {
      ctx.save();
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      const placedBoxes = [];
      const labelOrder = [...sortedNodes].sort((a, b) => {
        const pa = (a.id === state.selectedId || a.id === state.hoverId) ? 3 : (labelHubIds.has(a.id) ? 2 : 1);
        const pb = (b.id === state.selectedId || b.id === state.hoverId) ? 3 : (labelHubIds.has(b.id) ? 2 : 1);
        if (pa !== pb) return pb - pa;
        return a.sz - b.sz;
      });

      for (let i = 0; i < labelOrder.length; i++) {
        const n = labelOrder[i];
        const inTime = nodeInTime(n);
        const dimmed = nodeDimmed(n, focus);
        const isSel = n.id === state.selectedId;
        const isHov = n.id === state.hoverId;
        const isNeighbor = !!(focus && focus.relNodes.has(n.id));
        const mustShow = isSel || isHov || (state.search && !dimmed);

        if (!inTime && !isSel && !isHov) continue;
        if (state.labelMode === "hubs") {
          const show = mustShow || isNeighbor || labelHubIds.has(n.id);
          if (!show) continue;
        } else if (dimmed && !isSel && !isHov) {
          continue;
        }

        const txt = cleanLabel(n);
        const fs = Math.max(9.5, Math.min(13.0, 9.8 + n.pScale * 2.0));
        ctx.font = `${(isSel || isHov || n.centrality > 0.5) ? "700" : "600"} ${fs.toFixed(1)}px Segoe UI, system-ui, sans-serif`;
        const w = ctx.measureText(txt).width;
        const padX = 5, padY = 2;
        const lx = n.sx;
        const ly = n.sy + n.pr + 4;
        const rw = w + padX * 2;
        const rh = fs + padY * 2 + 1;
        let rx = lx - w * 0.5 - padX;
        let ry = ly - padY;

        // Avoid cluttering overlapping passive labels
        if (!mustShow) {
          const overlaps = placedBoxes.some(b =>
            !(rx + rw + 4 < b.x || rx > b.x + b.w + 4 || ry + rh + 2 < b.y || ry > b.y + b.h + 2)
          );
          if (overlaps) continue;
        }
        placedBoxes.push({ x: rx, y: ry, w: rw, h: rh });

        const fog = Math.max(0.45, Math.min(1, 1.3 - (n.sz - 460) / 1100));
        ctx.globalAlpha = (isSel || isHov) ? 1 : (dimmed ? 0.2 : Math.max(0.76, fog));
        ctx.fillStyle = isDark ? "rgba(10, 15, 25, 0.82)" : "rgba(255, 255, 255, 0.88)";
        ctx.beginPath();
        ctx.roundRect ? ctx.roundRect(rx, ry, rw, rh, 4) : ctx.rect(rx, ry, rw, rh);
        ctx.fill();

        if (isSel || isHov) {
          ctx.strokeStyle = isDark ? "rgba(56,189,248,0.85)" : "rgba(37,99,235,0.85)";
          ctx.lineWidth = 1;
          ctx.stroke();
        }
        ctx.fillStyle = isDark ? "#f1f5f9" : "#111827";
        ctx.fillText(txt, lx, ly);
      }
      ctx.restore();
    }
  }

  // ---------------- Hit Testing & Mouse Controls ----------------
  function hitTestNode(mx, my) {
    // Check front-to-back (smallest sz first)
    const front = nodes.filter(n => n.visible).sort((a, b) => a.sz - b.sz);
    for (let i = 0; i < front.length; i++) {
      const n = front[i];
      const hitR = Math.max(10, n.pr + 4);
      if (Math.hypot(mx - n.sx, my - n.sy) <= hitR) return n;
    }
    return null;
  }

  let pointerMode = null; // "orbit" | "pan" | "node"
  let downX = 0, downY = 0, lastX = 0, lastY = 0, movedDist = 0;

  canvas.addEventListener("contextmenu", ev => ev.preventDefault());

  canvas.addEventListener("mousedown", ev => {
    const rect = canvas.getBoundingClientRect();
    const mx = ev.clientX - rect.left;
    const my = ev.clientY - rect.top;
    downX = lastX = mx;
    downY = lastY = my;
    movedDist = 0;

    if (ev.button === 2 || ev.shiftKey) {
      pointerMode = "pan";
      canvas.classList.add("orbiting");
      return;
    }
    const hit = hitTestNode(mx, my);
    if (hit) {
      pointerMode = "node";
      dragNode = hit;
      canvas.classList.add("drag-node");
    } else {
      pointerMode = "orbit";
      canvas.classList.add("orbiting");
    }
  });

  window.addEventListener("mousemove", ev => {
    const rect = canvas.getBoundingClientRect();
    const mx = ev.clientX - rect.left;
    const my = ev.clientY - rect.top;
    const dx = mx - lastX;
    const dy = my - lastY;
    lastX = mx;
    lastY = my;

    if (pointerMode === "orbit") {
      movedDist += Math.hypot(dx, dy);
      cam.yaw += dx * 0.0065;
      cam.pitch = Math.max(-1.42, Math.min(1.42, cam.pitch + dy * 0.0065));
    } else if (pointerMode === "pan") {
      movedDist += Math.hypot(dx, dy);
      cam.panX += dx;
      cam.panY += dy;
    } else if (pointerMode === "node" && dragNode) {
      movedDist += Math.hypot(dx, dy);
      const b = cameraBasis();
      const s = 1 / Math.max(0.25, dragNode.pScale);
      dragNode.x += (b.right.x * dx + b.down.x * dy) * s;
      dragNode.y += (b.right.y * dx + b.down.y * dy) * s;
      dragNode.z += (b.right.z * dx + b.down.z * dy) * s;
      dragNode.vx = 0; dragNode.vy = 0; dragNode.vz = 0;
    } else {
      if (mx >= 0 && my >= 0 && mx <= viewW && my <= viewH) {
        const hit = hitTestNode(mx, my);
        state.hoverId = hit ? hit.id : null;
        canvas.classList.toggle("hover-node", !!hit);
      } else {
        state.hoverId = null;
        canvas.classList.remove("hover-node");
      }
    }
  });

  window.addEventListener("mouseup", () => {
    if (pointerMode === "node" && dragNode && movedDist < 5) {
      state.selectedId = state.selectedId === dragNode.id ? null : dragNode.id;
      renderRightPanel();
    } else if (pointerMode === "orbit" && movedDist < 5) {
      state.selectedId = null;
      renderRightPanel();
    }
    pointerMode = null;
    dragNode = null;
    canvas.classList.remove("orbiting", "drag-node");
  });

  canvas.addEventListener("dblclick", ev => {
    const rect = canvas.getBoundingClientRect();
    const hit = hitTestNode(ev.clientX - rect.left, ev.clientY - rect.top);
    if (hit) {
      hit.pinned = !hit.pinned;
      state.selectedId = hit.id;
      renderRightPanel();
    }
  });

  canvas.addEventListener("wheel", ev => {
    ev.preventDefault();
    const factor = ev.deltaY < 0 ? 0.90 : 1.11;
    cam.dist = Math.max(300, Math.min(2400, cam.dist * factor));
  }, { passive: false });

  // ---------------- UI Rendering ----------------
  const leftPanel = document.getElementById("left-panel");
  const rightPanel = document.getElementById("right-panel");
  const modeSwitch = document.getElementById("mode-switch");
  const layerFilters = document.getElementById("layer-filters");
  const searchBox = document.getElementById("search-box");
  const hudHint = document.getElementById("hud-hint");
  const hudMode = document.getElementById("hud-mode");

  const MODES = VALID_MODES;

  function renderToolbar() {
    const t = I18N[state.lang];
    document.querySelectorAll("#lang-switch button").forEach(b => {
      b.classList.toggle("active", b.dataset.lang === state.lang);
    });
    document.getElementById("theme-toggle").textContent = state.theme === "dark" ? t.themeToLight : t.themeToDark;
    searchBox.placeholder = t.searchPh;
    document.getElementById("btn-play").textContent = state.running ? t.pause : t.play;
    document.getElementById("btn-play").classList.toggle("active", state.running);
    document.getElementById("btn-autorot").textContent = t.autorot;
    document.getElementById("btn-autorot").classList.toggle("active", state.autoRotate);
    document.getElementById("btn-shake").textContent = t.shake;
    document.getElementById("btn-reset").textContent = t.resetView;
    document.getElementById("toggle-left").textContent = t.paramsBtn;
    document.getElementById("toggle-left").classList.toggle("active", state.showLeft);
    document.getElementById("toggle-right").textContent = t.inspectorBtn;
    document.getElementById("toggle-right").classList.toggle("active", state.showRight);
    document.getElementById("link-2d").textContent = t.link2d;
    hudHint.textContent = t.hint;
    hudMode.textContent = `${t.modes[state.mode]} — ${t.modeDesc[state.mode]}`;

    modeSwitch.innerHTML = "";
    MODES.forEach(m => {
      const btn = document.createElement("button");
      btn.textContent = t.modes[m];
      btn.className = state.mode === m ? "active" : "";
      btn.onclick = () => {
        state.mode = m;
        if (m === "tracks" && state.params.trackPull < 0.7) {
          state.params.trackPull = 1.05;
          renderLeftPanel();
        }
        if (m === "relief2d") {
          cam.yaw = 0.20; cam.pitch = 0.12;
        }
        if (m === "timeline") {
          state.autoRotate = false;
          cam.yaw = 0.14; cam.pitch = 0.16; cam.dist = 1120;
          cam.goalTX = 0; cam.goalTY = 0; cam.goalTZ = 0;
        }
        renderToolbar();
      };
      modeSwitch.appendChild(btn);
    });

    layerFilters.innerHTML = "";
    const allBtn = document.createElement("button");
    allBtn.className = "chip" + (state.activeLayer === "all" ? " active" : "");
    allBtn.textContent = t.allLayers;
    allBtn.onclick = () => { state.activeLayer = "all"; renderToolbar(); };
    layerFilters.appendChild(allBtn);

    Object.entries(DATA.layers).forEach(([lid, ls]) => {
      const btn = document.createElement("button");
      btn.className = "chip" + (state.activeLayer === lid ? " active" : "");
      btn.innerHTML = `<span class="layer-dot" style="background:${ls.fill};border-color:${ls.stroke}"></span>${tr(ls.name).split("—")[0].trim()}`;
      btn.onclick = () => {
        state.activeLayer = state.activeLayer === lid ? "all" : lid;
        renderToolbar();
      };
      layerFilters.appendChild(btn);
    });
  }

  function renderLeftPanel() {
    const t = I18N[state.lang];
    const sliders = [
      { key: "criteria", label: t.slCriteria, min: 0, max: 2.0, step: 0.05 },
      { key: "spring", label: t.slSpring, min: 0.1, max: 3.0, step: 0.05 },
      { key: "repulsion", label: t.slRepulsion, min: 0.2, max: 3.0, step: 0.05 },
      { key: "hierarchy", label: t.slHierarchy, min: 0.0, max: 2.5, step: 0.05 },
      { key: "trackPull", label: t.slTracks, min: 0.0, max: 2.0, step: 0.05 },
      { key: "damping", label: t.slDamping, min: 0.70, max: 0.97, step: 0.01 }
    ];

    leftPanel.innerHTML = `
      <div class="panel-title">${t.secTimeline}</div>
      <div class="control-block">
        <div class="slider-row">
          <div class="slider-head">
            <span>${t.slYear}</span>
            <span class="val" id="val-year">≤ ${state.yearCutoff}</span>
          </div>
          <input type="range" id="sl-year" min="${MIN_YEAR}" max="${MAX_YEAR}" step="1" value="${state.yearCutoff}">
        </div>
        <div style="display:flex;gap:5px">
          <button id="btn-evo-play" class="${state.yearPlaying ? "active" : ""}" style="flex:1;justify-content:center">${state.yearPlaying ? t.evoStop : t.evoPlay}</button>
          ${state.yearCutoff < MAX_YEAR ? `<button id="btn-evo-all">${t.evoAll}</button>` : ""}
        </div>
      </div>

      <div class="panel-title">${t.secPhysics}</div>
      <div class="control-block">
        ${sliders.map(s => `
          <div class="slider-row">
            <div class="slider-head">
              <span>${s.label}</span>
              <span class="val" id="val-${s.key}">${state.params[s.key].toFixed(2)}</span>
            </div>
            <input type="range" id="sl-${s.key}" min="${s.min}" max="${s.max}" step="${s.step}" value="${state.params[s.key]}">
          </div>
        `).join("")}
      </div>

      <div class="panel-title">${t.secVisual}</div>
      <div class="control-block">
        <div class="slider-row">
          <div class="slider-head"><span>${t.lblMode}</span></div>
          <div class="seg-group" id="lbl-mode-group">
            <button data-lm="all" class="${state.labelMode === "all" ? "active" : ""}">${t.lblAll}</button>
            <button data-lm="hubs" class="${state.labelMode === "hubs" ? "active" : ""}">${t.lblHubs}</button>
            <button data-lm="off" class="${state.labelMode === "off" ? "active" : ""}">${t.lblOff}</button>
          </div>
        </div>
        <label class="toggle-row"><span>${t.tgShells}</span><input type="checkbox" id="tg-shells" ${state.showShells ? "checked" : ""}></label>
        <label class="toggle-row"><span>${t.tgTrackLines}</span><input type="checkbox" id="tg-tracklines" ${state.showTrackLines ? "checked" : ""}></label>
        <label class="toggle-row"><span>${t.tgSizeByDeg}</span><input type="checkbox" id="tg-sizedeg" ${state.sizeByDeg ? "checked" : ""}></label>
        <label class="toggle-row"><span>${t.tgPulses}</span><input type="checkbox" id="tg-pulses" ${state.showPulses ? "checked" : ""}></label>
      </div>
    `;

    const yrSlider = document.getElementById("sl-year");
    const yrVal = document.getElementById("val-year");
    if (yrSlider) {
      yrSlider.addEventListener("input", () => {
        state.yearPlaying = false;
        state.yearCutoff = parseInt(yrSlider.value, 10);
        yrVal.textContent = `≤ ${state.yearCutoff}`;
        updateCountsTelemetry();
        const allBtn = document.getElementById("btn-evo-all");
        if ((state.yearCutoff < MAX_YEAR) !== !!allBtn) {
          renderLeftPanel();
        }
      });
    }
    const evoPlayBtn = document.getElementById("btn-evo-play");
    if (evoPlayBtn) {
      evoPlayBtn.onclick = () => {
        if (state.yearPlaying) {
          state.yearPlaying = false;
        } else {
          if (state.yearCutoff >= MAX_YEAR) state.yearCutoff = MIN_YEAR;
          state.yearPlaying = true;
          evoTimer = 0;
        }
        renderLeftPanel();
        updateCountsTelemetry();
      };
    }
    const evoAllBtn = document.getElementById("btn-evo-all");
    if (evoAllBtn) {
      evoAllBtn.onclick = () => {
        state.yearPlaying = false;
        state.yearCutoff = MAX_YEAR;
        renderLeftPanel();
        updateCountsTelemetry();
      };
    }

    sliders.forEach(s => {
      const el = document.getElementById(`sl-${s.key}`);
      const valEl = document.getElementById(`val-${s.key}`);
      el.addEventListener("input", () => {
        const v = parseFloat(el.value);
        state.params[s.key] = v;
        valEl.textContent = v.toFixed(2);
      });
    });

    leftPanel.querySelectorAll("#lbl-mode-group button").forEach(b => {
      b.onclick = () => {
        state.labelMode = b.dataset.lm;
        leftPanel.querySelectorAll("#lbl-mode-group button").forEach(x => x.classList.toggle("active", x === b));
      };
    });
    document.getElementById("tg-shells").onchange = ev => state.showShells = ev.target.checked;
    document.getElementById("tg-tracklines").onchange = ev => state.showTrackLines = ev.target.checked;
    document.getElementById("tg-sizedeg").onchange = ev => state.sizeByDeg = ev.target.checked;
    document.getElementById("tg-pulses").onchange = ev => state.showPulses = ev.target.checked;
  }

  function focusNode(id) {
    const n = nodesById[id];
    if (!n) return;
    state.selectedId = id;
    cam.goalTX = n.x;
    cam.goalTY = n.y;
    cam.goalTZ = n.z;
    renderRightPanel();
  }

  function renderRightPanel() {
    const t = I18N[state.lang];
    let selHtml = `<div class="empty-note">${t.emptySel}</div>`;

    if (state.selectedId && nodesById[state.selectedId]) {
      const n = nodesById[state.selectedId];
      const ls = DATA.layers[n.layer] || { fill: "#334155", stroke: "#94a3b8", text: "#fff", name: n.layer };
      const inc = edges.filter(e => e.to === n.id);
      const out = edges.filter(e => e.from === n.id);
      const incident = [...inc, ...out];
      let edgeStress = 0;
      if (incident.length) {
        incident.forEach(e => {
          const d = Math.max(12, Math.hypot(e.b.x - e.a.x, e.b.y - e.a.y, e.b.z - e.a.z));
          const ideal = 132 + (e.a.radius3d + e.b.radius3d) * 0.9 - Math.min(28, e.weight * 8);
          edgeStress += Math.abs(d - ideal) / Math.max(40, ideal);
        });
        edgeStress /= incident.length;
      }

      const trackLinks = (n.tracks || []).map(tid => {
        const fn = DATA.trackMap && DATA.trackMap[tid];
        return fn
          ? `<a href="../../../tracks/${fn}" target="_blank"><span>tracks/${fn}</span><span class="hub-deg">↗</span></a>`
          : `<span class="link-chip">[${tid}]</span>`;
      }).join("");

      const peerHtml = sharedByNode[n.idx].slice(0, 6).map(sp =>
        `<button class="link-chip" data-jump="${sp.peer.id}"><span>${cleanLabel(sp.peer)}</span><span class="hub-deg">[${sp.tracks.join(",")}]</span></button>`
      ).join("");

      selHtml = `
        <div class="node-card">
          <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
            <span class="badge-layer" style="background:${ls.fill};color:${ls.text};border-color:${ls.stroke}">${tr(ls.name)}</span>
            <span class="badge-year">${n.year}</span>
          </div>
          <h2>${cleanLabel(n)}</h2>
          ${tr(n.sub) ? `<div class="node-sub">${tr(n.sub)}</div>` : ""}
          ${tr(n.desc) ? `<div class="node-desc">${tr(n.desc)}</div>` : ""}
          <div style="display:flex;gap:6px">
            <button id="btn-pin-node" class="pin-btn ${n.pinned ? "pinned" : ""}" style="flex:1;justify-content:center">${n.pinned ? t.unpin : t.pin}</button>
            <button id="btn-focus-node" style="flex:0 0 auto">${t.focusCam}</button>
          </div>
          <div class="metrics-grid">
            <div class="metric-card"><div class="metric-label">${t.mInOut}</div><div class="metric-val">${n.inDeg} / ${n.outDeg}</div></div>
            <div class="metric-card"><div class="metric-label">${t.mTwoHop}</div><div class="metric-val">${n.twoHop}</div></div>
            <div class="metric-card"><div class="metric-label">${t.mCluster}</div><div class="metric-val">${n.clustering.toFixed(2)}</div></div>
            <div class="metric-card"><div class="metric-label">${t.mEdgeStress}</div><div class="metric-val">${edgeStress.toFixed(2)}</div></div>
          </div>
          ${trackLinks ? `<div class="panel-title">${t.secTracks}</div><div class="link-list">${trackLinks}</div>` : ""}
          ${inc.length ? `<div class="panel-title">${t.secIn} (${inc.length})</div><div class="link-list">${inc.map(e => `<button class="link-chip" data-jump="${e.from}"><span>${cleanLabel(e.a)}</span><span class="hub-deg">→</span></button>`).join("")}</div>` : ""}
          ${out.length ? `<div class="panel-title">${t.secOut} (${out.length})</div><div class="link-list">${out.map(e => `<button class="link-chip" data-jump="${e.to}"><span>${cleanLabel(e.b)}</span><span class="hub-deg">←</span></button>`).join("")}</div>` : ""}
          ${peerHtml ? `<div class="panel-title">${t.secShared}</div><div class="link-list">${peerHtml}</div>` : ""}
        </div>
      `;
    }

    rightPanel.innerHTML = `
      <div class="panel-title">${t.secTelemetry}</div>
      <div class="metrics-grid">
        <div class="metric-card"><div class="metric-label">${t.mNodes}</div><div class="metric-val" id="tel-counts">${N} / ${edges.length}</div></div>
        <div class="metric-card"><div class="metric-label">${t.mStress}</div><div class="metric-val" id="tel-stress">${telemetry.stress.toFixed(2)}</div></div>
        <div class="metric-card"><div class="metric-label">${t.mAvgLen}</div><div class="metric-val" id="tel-len">${telemetry.avgLen.toFixed(0)}</div></div>
        <div class="metric-card"><div class="metric-label">${t.mPinned}</div><div class="metric-val" id="tel-pin">${telemetry.pinnedCount}</div></div>
      </div>

      <div class="panel-title">${t.secHubs}</div>
      <div class="hub-list">
        ${topHubs.map(h => `
          <button class="hub-btn" data-jump="${h.id}">
            <span>${cleanLabel(h)}</span>
            <span class="hub-deg">${h.deg}</span>
          </button>
        `).join("")}
      </div>

      <div class="divider"></div>
      ${selHtml}
    `;

    rightPanel.querySelectorAll("[data-jump]").forEach(btn => {
      btn.onclick = () => focusNode(btn.dataset.jump);
    });
    const pinBtn = document.getElementById("btn-pin-node");
    if (pinBtn && state.selectedId && nodesById[state.selectedId]) {
      pinBtn.onclick = () => {
        const n = nodesById[state.selectedId];
        n.pinned = !n.pinned;
        renderRightPanel();
      };
    }
    const focBtn = document.getElementById("btn-focus-node");
    if (focBtn && state.selectedId) {
      focBtn.onclick = () => focusNode(state.selectedId);
    }
  }

  // ---------------- Bind Topbar Events ----------------
  document.querySelectorAll("#lang-switch button").forEach(btn => {
    btn.onclick = () => {
      state.lang = btn.dataset.lang;
      document.documentElement.lang = state.lang === "ua" ? "uk" : "en";
      renderToolbar();
      renderLeftPanel();
      renderRightPanel();
    };
  });
  document.getElementById("theme-toggle").onclick = () => {
    state.theme = state.theme === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", state.theme);
    renderToolbar();
  };
  document.getElementById("btn-play").onclick = () => {
    state.running = !state.running;
    renderToolbar();
  };
  document.getElementById("btn-autorot").onclick = () => {
    state.autoRotate = !state.autoRotate;
    renderToolbar();
  };
  document.getElementById("btn-shake").onclick = shakeNodes;
  document.getElementById("btn-reset").onclick = resetCamera;
  document.getElementById("toggle-left").onclick = () => {
    state.showLeft = !state.showLeft;
    leftPanel.classList.toggle("collapsed", !state.showLeft);
    renderToolbar();
    setTimeout(resizeCanvas, 180);
  };
  document.getElementById("toggle-right").onclick = () => {
    state.showRight = !state.showRight;
    rightPanel.classList.toggle("collapsed", !state.showRight);
    renderToolbar();
    setTimeout(resizeCanvas, 180);
  };
  searchBox.addEventListener("input", () => {
    state.search = searchBox.value.trim();
  });

  // Initial UI render
  renderToolbar();
  renderLeftPanel();
  renderRightPanel();

  // ---------------- Animation Loop ----------------
  let lastFrame = performance.now();
  let lastTelUpdate = 0;
  let evoTimer = 0;

  function updateCountsTelemetry() {
    const elC = document.getElementById("tel-counts");
    if (!elC) return;
    if (state.yearCutoff >= MAX_YEAR) {
      elC.textContent = `${N} / ${edges.length}`;
    } else {
      let an = 0, ae = 0;
      for (let i = 0; i < N; i++) if (nodeInTime(nodes[i])) an++;
      for (let i = 0; i < edges.length; i++) if (nodeInTime(edges[i].a) && nodeInTime(edges[i].b)) ae++;
      elC.textContent = `${an}/${N} · ${ae}/${edges.length}`;
    }
  }
  updateCountsTelemetry();

  function frame(now) {
    const dtSec = Math.min(0.05, (now - lastFrame) / 1000);
    lastFrame = now;
    timeSec += dtSec;

    if (state.yearPlaying) {
      evoTimer += dtSec;
      if (evoTimer >= 1.1) {
        evoTimer = 0;
        const curIdx = MILESTONE_YEARS.findIndex(y => y >= state.yearCutoff);
        const nextIdx = curIdx < 0 ? 0 : curIdx + 1;
        if (nextIdx >= MILESTONE_YEARS.length) {
          state.yearCutoff = MAX_YEAR;
          state.yearPlaying = false;
        } else {
          state.yearCutoff = MILESTONE_YEARS[nextIdx];
        }
        renderLeftPanel();
        updateCountsTelemetry();
      }
    }

    if (state.running) {
      stepPhysics(0.72);
    }
    if (state.autoRotate && pointerMode !== "orbit" && pointerMode !== "node") {
      cam.yaw += dtSec * 0.11;
    }
    // Smooth camera focus interpolation
    cam.targetX += (cam.goalTX - cam.targetX) * 0.08;
    cam.targetY += (cam.goalTY - cam.targetY) * 0.08;
    cam.targetZ += (cam.goalTZ - cam.targetZ) * 0.08;

    drawScene();

    if (now - lastTelUpdate > 240) {
      lastTelUpdate = now;
      const elS = document.getElementById("tel-stress");
      const elL = document.getElementById("tel-len");
      const elP = document.getElementById("tel-pin");
      if (elS) elS.textContent = telemetry.stress.toFixed(2);
      if (elL) elL.textContent = telemetry.avgLen.toFixed(0);
      if (elP) elP.textContent = String(telemetry.pinnedCount);
      updateCountsTelemetry();
    }

    requestAnimationFrame(frame);
  }
  canvasReady = true;
  resizeCanvas();
  requestAnimationFrame(frame);
})();
</script>
</body>
</html>
"""
    return (
        template
        .replace("__TITLE__", title)
        .replace("__VIEWER_2D__", viewer_2d_esc)
        .replace("__PAYLOAD_JSON__", payload_json)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Render {H_1} declarative mind map JSON -> interactive 3D HTML graph")
    parser.add_argument("input_json", type=Path, help="Path to mindmap_vN.json")
    parser.add_argument("--out", type=Path, required=True, help="Output build directory")
    parser.add_argument("--tracks-dir", type=Path, default=None, help="Path to tracks/ directory")
    parser.add_argument("--check", action="store_true", help="Run referential & offline validation")
    args = parser.parse_args()

    data = json.loads(args.input_json.read_text(encoding="utf-8"))
    track_map = build_track_map(args.tracks_dir)
    stem = args.input_json.stem
    viewer_2d_name = f"{stem}_viewer.html"
    html_text = render_3d_html(data, track_map, viewer_2d_name)

    args.out.mkdir(parents=True, exist_ok=True)
    out_path = args.out / f"{stem}_3d.html"
    out_path.write_text(html_text, encoding="utf-8")
    print(f"Generated: {out_path} ({len(html_text)} chars)")

    if args.check:
        errors = validate(data, html_text, track_map)
        if errors:
            print(f"VALIDATION FAILED ({len(errors)} issue(s)):")
            for err in errors:
                print("  -", err)
            return 1
        cov = len({tid for n in data["nodes"] for tid in (n.get("tracks") or [])})
        print(
            f"VALIDATION OK: {len(data['nodes'])} nodes, {len(data['edges'])} edges, "
            f"{cov}/{len(track_map)} tracks covered, 0 external deps."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
