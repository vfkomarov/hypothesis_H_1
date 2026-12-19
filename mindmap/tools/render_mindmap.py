#!/usr/bin/env python3
"""Zero-dependency declarative renderer & validator for {H_1} Mind Map JSON -> SVG + HTML.

Uses only Python 3 standard library.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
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


def is_ancestor(node_id: str, maybe_desc: str, nodes_by_id: dict[str, dict[str, Any]]) -> bool:
    cur = nodes_by_id[maybe_desc].get("parent")
    seen: set[str] = set()
    while cur and cur not in seen:
        if cur == node_id:
            return True
        seen.add(cur)
        parent_node = nodes_by_id.get(cur)
        if not parent_node:
            break
        cur = parent_node.get("parent")
    return False


def has_common_ancestor_in_chain(a: str, b: str, nodes_by_id: dict[str, dict[str, Any]]) -> bool:
    return is_ancestor(a, b, nodes_by_id) or is_ancestor(b, a, nodes_by_id)


def compute_edge_geometry(
    n1: dict[str, Any],
    n2: dict[str, Any],
    bend: float = 0.0,
    start_pad: float = 2.0,
    end_pad: float = 4.0,
) -> tuple[float, float, float, float, float, float, float, float]:
    """Return (sx, sy, cx, cy, ex, ey, lx, ly) for a quadratic Bezier trimmed to circle boundaries."""
    x1, y1, r1 = float(n1["x"]), float(n1["y"]), float(n1["r"])
    x2, y2, r2 = float(n2["x"]), float(n2["y"]), float(n2["r"])
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return x1, y1, x1, y1, x2, y2, x1, y1

    mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    nx, ny = -dy / dist, dx / dist
    cx, cy = mx + nx * bend, my + ny * bend

    # Tangent at start: from n1 center toward control point
    sdx, sdy = cx - x1, cy - y1
    sdist = math.hypot(sdx, sdy)
    if sdist < 1e-6:
        sdx, sdy, sdist = dx, dy, dist
    sx = x1 + (sdx / sdist) * (r1 + start_pad)
    sy = y1 + (sdy / sdist) * (r1 + start_pad)

    # Tangent at end: from control point toward n2 center
    edx, edy = x2 - cx, y2 - cy
    edist = math.hypot(edx, edy)
    if edist < 1e-6:
        edx, edy, edist = dx, dy, dist
    ex = x2 - (edx / edist) * (r2 + end_pad)
    ey = y2 - (edy / edist) * (r2 + end_pad)

    # Midpoint on quadratic Bezier (t = 0.5) for optional edge label
    lx = 0.25 * sx + 0.5 * cx + 0.25 * ex
    ly = 0.25 * sy + 0.5 * cy + 0.25 * ey
    return sx, sy, cx, cy, ex, ey, lx, ly


def render_multiline_text(
    lines: list[str],
    x: float,
    y: float,
    font_size: float,
    fill: str,
    font_weight: str = "500",
    font_style: str = "normal",
    letter_spacing: float = 0.0,
    line_height: float = 1.18,
    extra_cls: str = "",
) -> str:
    step = font_size * line_height
    start_y = y - (len(lines) - 1) * step / 2.0
    cls_attr = f' class="{extra_cls}"' if extra_cls else ""
    ls_attr = f' letter-spacing="{letter_spacing}"' if letter_spacing else ""
    tspans = []
    for i, line in enumerate(lines):
        dy = 0 if i == 0 else step
        tspans.append(
            f'<tspan x="{x:.1f}" dy="{dy:.1f}">{html.escape(line)}</tspan>'
        )
    return (
        f'<text x="{x:.1f}" y="{start_y:.1f}" text-anchor="middle" '
        f'dominant-baseline="central" font-size="{font_size:.1f}" '
        f'font-weight="{font_weight}" font-style="{font_style}" '
        f'fill="{fill}"{ls_attr}{cls_attr}>{"".join(tspans)}</text>'
    )


def estimate_font_size(label: str, r: float, has_offset: bool = False) -> float:
    lines = [ln for ln in label.split("\n") if ln.strip()]
    max_len = max((len(ln) for ln in lines), default=1)
    n_lines = max(len(lines), 1)
    if has_offset:
        base = min(15.0, max(10.5, r * 0.095))
        return round(base, 1)
    # Fit comfortably inside circle chord
    avail_w = r * 1.66
    avail_h = r * 1.28
    by_w = avail_w / max(max_len * 0.54, 1.0)
    by_h = avail_h / (n_lines * 1.22)
    return round(max(9.0, min(16.0, by_w, by_h)), 1)


def render_badge(node: dict[str, Any]) -> str:
    badge = node.get("badge")
    if not badge:
        return ""
    x, y, r = float(node["x"]), float(node["y"]), float(node["r"])
    if badge == "forbidden":
        br = max(r * 0.90, r - 3.0)
        d = br * 0.7071
        return (
            f'<g class="node-badge badge-forbidden" pointer-events="none">'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{br:.1f}" fill="none" stroke="#d92d20" stroke-width="3.6" opacity="0.80"/>'
            f'<line x1="{x - d:.1f}" y1="{y - d:.1f}" x2="{x + d:.1f}" y2="{y + d:.1f}" '
            f'stroke="#d92d20" stroke-width="3.6" stroke-linecap="round" opacity="0.72"/>'
            f'</g>'
        )
    if badge == "check":
        cx, cy = x, y + r * 0.78
        s = max(11.0, min(18.0, r * 0.34))
        return (
            f'<g class="node-badge badge-check" pointer-events="none">'
            f'<path d="M {cx - s * 0.75:.1f} {cy:.1f} L {cx - s * 0.2:.1f} {cy + s * 0.55:.1f} '
            f'L {cx + s * 0.85:.1f} {cy - s * 0.75:.1f}" fill="none" stroke="#16a34a" '
            f'stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
            f'</g>'
        )
    if badge == "question":
        qx, qy = x - r * 0.56, y + r * 0.74
        fs = max(32.0, min(58.0, r * 0.78))
        return (
            f'<g class="node-badge badge-question" pointer-events="none">'
            f'<text x="{qx:.1f}" y="{qy:.1f}" text-anchor="middle" dominant-baseline="central" '
            f'font-size="{fs:.1f}" font-weight="800" fill="#eab308" stroke="#92400e" stroke-width="1.2">?</text>'
            f'</g>'
        )
    return ""


def render_svg(
    data: dict[str, Any],
    lang: str,
    track_map: dict[str, str],
) -> str:
    canvas = data["canvas"]
    width = int(canvas["width"])
    height = int(canvas["height"])
    bg = canvas.get("background", "#fdfdfb")
    meta = data.get("meta", {})
    layers = data["layers"]
    ribbons = data.get("ribbons", [])
    nodes = data["nodes"]
    edges = data["edges"]
    nodes_by_id = {n["id"]: n for n in nodes}

    parts: list[str] = []
    parts.append('<?xml version="1.0" encoding="UTF-8"?>')
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" '
        f'font-family="Segoe UI, Inter, DejaVu Sans, Arial, sans-serif">'
    )
    title_str = get_lang(meta.get("title"), lang, "{H_1} Mind Map")
    parts.append(f"<title>{html.escape(title_str)}</title>")

    # Collect distinct edge colors for clean SVG markers
    default_edge_color = "#2e3440"
    marker_colors: dict[str, str] = {"default": default_edge_color}
    for e in edges:
        c = e.get("color") or default_edge_color
        if c not in marker_colors.values():
            key = re.sub(r"[^a-zA-Z0-9]", "", c) or f"c{len(marker_colors)}"
            marker_colors[key] = c
    color_to_key = {v: k for k, v in marker_colors.items()}

    parts.append("<defs>")
    for key, col in marker_colors.items():
        parts.append(
            f'<marker id="arrow-end-{key}" viewBox="0 0 10 10" refX="8.5" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M 0 1.4 L 9.2 5 L 0 8.6 z" fill="{col}"/></marker>'
        )
        parts.append(
            f'<marker id="arrow-start-{key}" viewBox="0 0 10 10" refX="1.5" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M 10 1.4 L 0.8 5 L 10 8.6 z" fill="{col}"/></marker>'
        )
    parts.append(
        '<filter id="soft-shadow" x="-10%" y="-10%" width="120%" height="120%">'
        '<feDropShadow dx="0" dy="1.5" stdDeviation="2" flood-color="#1f2937" flood-opacity="0.10"/>'
        "</filter>"
    )
    parts.append("</defs>")

    # Background
    parts.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="{bg}"/>')

    # Header
    parts.append('<g class="mm-header">')
    parts.append(
        f'<text x="{width / 2:.1f}" y="44" text-anchor="middle" '
        f'font-size="31" font-weight="700" font-style="italic" fill="#182230">'
        f'{html.escape(title_str)}</text>'
    )
    subtitle_str = get_lang(meta.get("subtitle"), lang)
    if subtitle_str:
        parts.append(
            f'<text x="{width / 2:.1f}" y="72" text-anchor="middle" '
            f'font-size="14.5" fill="#4b5563">{html.escape(subtitle_str)}</text>'
        )
    parts.append(
        f'<line x1="60" y1="88" x2="{width - 60}" y2="88" stroke="#d5d9df" stroke-width="1"/>'
    )
    parts.append("</g>")

    # Layer 0: Background ribbons
    parts.append('<g class="mm-ribbons">')
    for idx, rib in enumerate(ribbons):
        d = rib["path_d"]
        rw = float(rib.get("width", 42))
        rc = rib.get("color", "#8f98a3")
        op = float(rib.get("opacity", 0.24))
        parts.append(
            f'<path id="ribbon-{idx}" d="{d}" fill="none" stroke="{rc}" '
            f'stroke-width="{rw:.1f}" stroke-linecap="round" stroke-linejoin="round" '
            f'opacity="{op:.2f}"/>'
        )
        if rib.get("arrow_head"):
            ah = rib["arrow_head"]
            parts.append(
                f'<polygon points="{ah}" fill="{rc}" opacity="{min(0.45, op + 0.12):.2f}"/>'
            )
    parts.append("</g>")

    # Layer 1: Node circles + labels sorted by z-order so parent rings sit underneath children
    sorted_nodes = sorted(nodes, key=lambda n: (int(n.get("z", 0)), -float(n["r"])))
    parts.append('<g class="mm-nodes">')
    for n in sorted_nodes:
        nid = n["id"]
        x, y, r = float(n["x"]), float(n["y"]), float(n["r"])
        lid = n["layer"]
        lstyle = layers[lid]
        fill = n.get("fill") or lstyle["fill"]
        stroke = n.get("stroke") or lstyle["stroke"]
        text_fill = n.get("text_color") or lstyle["text"]
        sw = float(n.get("stroke_width", 1.8))
        dash_attr = ' stroke-dasharray="6,4"' if n.get("dashed") else ""
        label_str = get_lang(n.get("label"), lang, nid)
        sub_str = get_lang(n.get("sub"), lang)
        desc_str = get_lang(n.get("desc"), lang)
        tracks = n.get("tracks") or []
        tracks_str = f"[{', '.join(tracks)}]" if tracks else ""
        label_offset = n.get("label_offset")
        has_offset = bool(label_offset)
        shadow_attr = ' filter="url(#soft-shadow)"' if (r >= 40 and not has_offset and int(n.get("z", 0)) >= 1) else ""

        tooltip_lines = [label_str.replace("\n", " ")]
        if sub_str:
            tooltip_lines.append(sub_str)
        if tracks_str:
            tooltip_lines.append(("Треки: " if lang == "ua" else "Tracks: ") + ", ".join(tracks))
        if desc_str:
            tooltip_lines.append(desc_str)
        tooltip_txt = " | ".join(tooltip_lines)

        parts.append(
            f'<g class="mm-node" data-id="{html.escape(nid)}" data-layer="{html.escape(lid)}">'
        )
        parts.append(f"<title>{html.escape(tooltip_txt)}</title>")
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw:.1f}"{dash_attr}{shadow_attr}/>'
        )

        lines = label_str.split("\n")
        fs = float(n.get("font_size") or estimate_font_size(label_str, r, has_offset=has_offset))
        fw = "700" if (has_offset or n.get("bold") or lid in ("seed", "dark")) else "600"
        fstyle = "italic" if n.get("italic") else "normal"

        if has_offset:
            lx = x + float(label_offset[0])
            ly = y + float(label_offset[1])
            parts.append(
                render_multiline_text(
                    lines, lx, ly, fs, text_fill, font_weight=fw, font_style=fstyle,
                    letter_spacing=0.4, extra_cls="node-label"
                )
            )
            if sub_str:
                parts.append(
                    f'<text x="{lx:.1f}" y="{ly + len(lines) * fs * 0.62 + 8:.1f}" '
                    f'text-anchor="middle" dominant-baseline="central" font-size="{max(9.0, fs - 2.2):.1f}" '
                    f'fill="{text_fill}" opacity="0.82" class="node-sub">{html.escape(sub_str)}</text>'
                )
            if tracks_str:
                extra_y = 20 if sub_str else 9
                parts.append(
                    f'<text x="{lx:.1f}" y="{ly + len(lines) * fs * 0.62 + extra_y:.1f}" '
                    f'text-anchor="middle" dominant-baseline="central" font-size="9.5" '
                    f'font-weight="600" fill="{text_fill}" opacity="0.72" class="node-tracks">{html.escape(tracks_str)}</text>'
                )
        else:
            # Vertically nudge label up slightly if we show sub/tracks inside circle
            y_shift = 0.0
            if sub_str and tracks_str:
                y_shift = -9.5
            elif sub_str or tracks_str:
                y_shift = -5.5
            parts.append(
                render_multiline_text(
                    lines, x, y + y_shift, fs, text_fill, font_weight=fw, font_style=fstyle,
                    extra_cls="node-label"
                )
            )
            bottom_y = y + y_shift + (len(lines) * fs * 1.18) / 2.0 + 7.5
            if sub_str:
                parts.append(
                    f'<text x="{x:.1f}" y="{bottom_y:.1f}" text-anchor="middle" '
                    f'dominant-baseline="central" font-size="{max(8.2, min(10.8, fs - 1.8)):.1f}" '
                    f'fill="{text_fill}" opacity="0.80" class="node-sub">{html.escape(sub_str)}</text>'
                )
                bottom_y += 11.5
            if tracks_str:
                parts.append(
                    f'<text x="{x:.1f}" y="{bottom_y:.1f}" text-anchor="middle" '
                    f'dominant-baseline="central" font-size="{max(7.8, min(9.8, fs - 2.0)):.1f}" '
                    f'font-weight="600" fill="{text_fill}" opacity="0.68" class="node-tracks">{html.escape(tracks_str)}</text>'
                )

        parts.append("</g>")
    parts.append("</g>")

    # Layer 2: Edges on top of outer rings (so lines into inner nodes are clear)
    parts.append('<g class="mm-edges">')
    for idx, e in enumerate(edges):
        src_id, dst_id = e["from"], e["to"]
        n1, n2 = nodes_by_id[src_id], nodes_by_id[dst_id]
        bend = float(e.get("bend", 0.0))
        weight = float(e.get("weight", 1.5))
        col = e.get("color") or default_edge_color
        ckey = color_to_key[col]
        dashed = ' stroke-dasharray="5,4"' if e.get("dashed") else ""
        op = float(e.get("opacity", 0.80))
        sx, sy, cx, cy, ex, ey, lx, ly = compute_edge_geometry(n1, n2, bend=bend)
        m_end = f' marker-end="url(#arrow-end-{ckey})"'
        m_start = f' marker-start="url(#arrow-start-{ckey})"' if e.get("both") else ""
        elabel = get_lang(e.get("label"), lang)

        parts.append(
            f'<g class="mm-edge" data-from="{html.escape(src_id)}" '
            f'data-to="{html.escape(dst_id)}" data-idx="{idx}">'
        )
        parts.append(
            f'<path d="M {sx:.1f} {sy:.1f} Q {cx:.1f} {cy:.1f} {ex:.1f} {ey:.1f}" '
            f'fill="none" stroke="{col}" stroke-width="{weight:.2f}" '
            f'stroke-linecap="round" opacity="{op:.2f}"{dashed}{m_start}{m_end}/>'
        )
        if elabel:
            parts.append(
                f'<rect x="{lx - len(elabel) * 3.1 - 4:.1f}" y="{ly - 8:.1f}" '
                f'width="{len(elabel) * 6.2 + 8:.1f}" height="15" rx="4" fill="{bg}" opacity="0.88"/>'
                f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" '
                f'dominant-baseline="central" font-size="9.2" font-weight="600" fill="{col}">'
                f'{html.escape(elabel)}</text>'
            )
        parts.append("</g>")
    parts.append("</g>")

    # Layer 3: Badges rendered cleanly above edges
    parts.append('<g class="mm-badges">')
    for n in sorted_nodes:
        b = render_badge(n)
        if b:
            parts.append(
                f'<g class="mm-badge-wrap" data-id="{html.escape(n["id"])}" '
                f'data-layer="{html.escape(n["layer"])}">{b}</g>'
            )
    parts.append("</g>")

    # Legend & footer
    legend_y = height - 92
    parts.append('<g class="mm-legend">')
    parts.append(
        f'<line x1="60" y1="{legend_y - 26}" x2="{width - 60}" y2="{legend_y - 26}" '
        f'stroke="#d5d9df" stroke-width="1"/>'
    )
    legend_items = list(layers.items())
    total_items = len(legend_items)
    usable_w = width - 140
    slot_w = usable_w / max(total_items, 1)
    for i, (lid, lstyle) in enumerate(legend_items):
        lx = 70 + slot_w * i + 10
        lname = get_lang(lstyle.get("name"), lang, lid)
        parts.append(
            f'<circle cx="{lx + 9:.1f}" cy="{legend_y:.1f}" r="9" '
            f'fill="{lstyle["fill"]}" stroke="{lstyle["stroke"]}" stroke-width="1.8"/>'
        )
        parts.append(
            f'<text x="{lx + 24:.1f}" y="{legend_y:.1f}" text-anchor="start" '
            f'dominant-baseline="central" font-size="11.5" font-weight="600" fill="#2c333f">'
            f'{html.escape(lname)}</text>'
        )
    parts.append("</g>")

    footer_str = get_lang(meta.get("footer"), lang)
    if footer_str:
        parts.append(
            f'<text x="{width - 56}" y="{height - 32}" text-anchor="end" '
            f'font-size="11.5" fill="#4b5563">{html.escape(footer_str)}</text>'
        )
    parts.append(
        f'<text x="56" y="{height - 32}" text-anchor="start" '
        f'font-size="11" fill="#6b7280">'
        f'{html.escape("Вузол → [NN]: прив’язка до tracks/NN_*.md" if lang == "ua" else "Node → [NN]: linked to tracks/NN_*.md")}'
        f" · v{html.escape(str(meta.get('version', '2.0')))} ({html.escape(str(meta.get('date', '')))})"
        f"</text>"
    )

    parts.append("</svg>")
    return "\n".join(parts)


def render_viewer_html(
    data: dict[str, Any],
    svg_ua: str,
    svg_en: str,
    track_map: dict[str, str],
    viewer_3d_filename: str = "mindmap_v2_3d.html",
) -> str:
    payload = {
        "meta": data["meta"],
        "layers": data["layers"],
        "nodes": data["nodes"],
        "edges": data["edges"],
        "trackMap": track_map,
    }
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    title = html.escape(get_lang(data["meta"].get("title"), "ua", "{H_1} Mind Map v2"))
    # Strip xml declaration before embedding inline SVG
    svg_ua_inline = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg_ua)
    svg_en_inline = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg_en)

    return f"""<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  :root {{
    --bg: #f6f7f9;
    --panel: #ffffff;
    --border: #d8dee6;
    --text: #182230;
    --muted: #556274;
    --accent: #2563eb;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: "Segoe UI", Inter, system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
    height: 100vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }}
  .toolbar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    padding: 8px 14px;
    background: var(--panel);
    border-bottom: 1px solid var(--border);
    z-index: 10;
  }}
  .toolbar-group {{
    display: flex;
    align-items: center;
    gap: 4px;
    padding-right: 10px;
    border-right: 1px solid var(--border);
  }}
  .toolbar-group:last-child {{ border-right: none; padding-right: 0; }}
  button {{
    border: 1px solid var(--border);
    background: #fff;
    color: var(--text);
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.12s ease;
  }}
  button:hover {{ background: #eff3f8; }}
  button.active {{
    background: var(--accent);
    color: #fff;
    border-color: var(--accent);
  }}
  .nav-btn {{
    border: 1px solid #bfdbfe;
    background: #eff6ff;
    color: var(--accent);
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 12px;
    font-weight: 600;
    text-decoration: none;
    transition: all 0.12s ease;
    white-space: nowrap;
  }}
  .nav-btn:hover {{ background: #dbeafe; }}
  .search {{
    padding: 4px 9px;
    border: 1px solid var(--border);
    border-radius: 6px;
    font-size: 12px;
    width: 170px;
  }}
  .hint {{
    margin-left: auto;
    font-size: 11px;
    color: var(--muted);
  }}
  .workspace {{
    flex: 1;
    display: flex;
    position: relative;
    overflow: hidden;
  }}
  .stage {{
    flex: 1;
    overflow: hidden;
    position: relative;
    cursor: grab;
    background: #fdfdfb;
  }}
  .stage.dragging {{ cursor: grabbing; }}
  .canvas-wrap {{
    transform-origin: 0 0;
    position: absolute;
    top: 0;
    left: 0;
  }}
  .canvas-wrap svg {{
    display: block;
    user-select: none;
  }}
  .canvas-wrap.hidden {{ display: none; }}
  .mm-node {{ cursor: pointer; transition: opacity 0.15s ease; }}
  .mm-edge {{ transition: opacity 0.15s ease; }}
  .mm-badge-wrap {{ transition: opacity 0.15s ease; }}
  .dimmed {{ opacity: 0.12 !important; }}
  .highlighted-edge path {{ stroke-width: 2.8 !important; opacity: 1 !important; }}
  .highlighted-node circle {{ stroke-width: 3.4 !important; }}
  .sidebar {{
    width: 320px;
    background: var(--panel);
    border-left: 1px solid var(--border);
    padding: 16px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }}
  .sidebar h2 {{
    margin: 0;
    font-size: 16px;
    line-height: 1.3;
  }}
  .badge-layer {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    border: 1px solid rgba(0,0,0,0.15);
  }}
  .desc {{
    font-size: 13px;
    line-height: 1.5;
    color: #2b3648;
  }}
  .section-title {{
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--muted);
    font-weight: 700;
    margin-bottom: 4px;
  }}
  .link-list {{
    display: flex;
    flex-direction: column;
    gap: 4px;
  }}
  .link-list a, .link-chip {{
    font-size: 12px;
    color: var(--accent);
    text-decoration: none;
    padding: 4px 8px;
    border: 1px solid #dbeafe;
    background: #eff6ff;
    border-radius: 6px;
    cursor: pointer;
    text-align: left;
  }}
  .link-list a:hover, .link-chip:hover {{ background: #dbeafe; }}
  .empty {{
    font-size: 13px;
    color: var(--muted);
    line-height: 1.5;
  }}
</style>
</head>
<body>
<div class="toolbar">
  <div class="toolbar-group" id="lang-switch">
    <button data-lang="ua" class="active">UA</button>
    <button data-lang="en">EN</button>
  </div>
  <div class="toolbar-group" id="layer-filters"></div>
  <div class="toolbar-group">
    <input class="search" id="search-box" type="search" placeholder="Пошук вузла / треку...">
  </div>
  <div class="toolbar-group">
    <button id="zoom-in">+</button>
    <button id="zoom-out">−</button>
    <button id="reset-view">Reset</button>
  </div>
  <div class="toolbar-group">
    <a class="nav-btn" id="link-3d" href="{html.escape(viewer_3d_filename)}">3D Хмара →</a>
  </div>
  <div class="hint" id="hint-text">Колесо: масштаб · Перетягування: зсув · Клік: деталі</div>
</div>
<div class="workspace">
  <div class="stage" id="stage">
    <div class="canvas-wrap" id="wrap-ua">{svg_ua_inline}</div>
    <div class="canvas-wrap hidden" id="wrap-en">{svg_en_inline}</div>
  </div>
  <aside class="sidebar" id="sidebar"></aside>
</div>
<script>
const DATA = {payload_json};
const nodesById = Object.fromEntries(DATA.nodes.map(n => [n.id, n]));
let currentLang = "ua";
let activeLayer = "all";
let selectedId = null;
let hoverId = null;
let searchQuery = "";

let scale = 0.45, tx = 40, ty = 16;
const stage = document.getElementById("stage");
const wrapUa = document.getElementById("wrap-ua");
const wrapEn = document.getElementById("wrap-en");
const sidebar = document.getElementById("sidebar");
const searchBox = document.getElementById("search-box");

function activeWrap() {{ return currentLang === "ua" ? wrapUa : wrapEn; }}
function t(obj) {{
  if (!obj) return "";
  return typeof obj === "string" ? obj : (obj[currentLang] || obj.ua || obj.en || "");
}}
function applyTransform() {{
  const tr = `translate(${{tx}}px, ${{ty}}px) scale(${{scale}})`;
  wrapUa.style.transform = tr;
  wrapEn.style.transform = tr;
}}
function fitView() {{
  const svg = activeWrap().querySelector("svg");
  const vb = svg.viewBox.baseVal;
  const sw = stage.clientWidth || 1000;
  const sh = stage.clientHeight || 800;
  scale = Math.min((sw - 24) / vb.width, (sh - 24) / vb.height);
  tx = (sw - vb.width * scale) / 2;
  ty = (sh - vb.height * scale) / 2;
  applyTransform();
}}

function renderLayerButtons() {{
  const box = document.getElementById("layer-filters");
  box.innerHTML = "";
  const allBtn = document.createElement("button");
  allBtn.textContent = currentLang === "ua" ? "Усі" : "All";
  allBtn.className = activeLayer === "all" ? "active" : "";
  allBtn.onclick = () => {{ activeLayer = "all"; renderLayerButtons(); applyHighlights(); }};
  box.appendChild(allBtn);
  Object.entries(DATA.layers).forEach(([lid, ls]) => {{
    const btn = document.createElement("button");
    btn.textContent = t(ls.name).split("—")[0].trim();
    btn.className = activeLayer === lid ? "active" : "";
    btn.onclick = () => {{ activeLayer = lid; renderLayerButtons(); applyHighlights(); }};
    box.appendChild(btn);
  }});
}}

function relatedSet(focusId) {{
  const relNodes = new Set([focusId]);
  const relEdges = new Set();
  DATA.edges.forEach((e, idx) => {{
    if (e.from === focusId || e.to === focusId) {{
      relEdges.add(String(idx));
      relNodes.add(e.from);
      relNodes.add(e.to);
    }}
  }});
  return {{ relNodes, relEdges }};
}}

function matchesSearch(n) {{
  if (!searchQuery) return true;
  const q = searchQuery.toLowerCase();
  const hay = [n.id, t(n.label), t(n.sub), t(n.desc), ...(n.tracks || [])].join(" ").toLowerCase();
  return hay.includes(q);
}}

function applyHighlights() {{
  const svg = activeWrap().querySelector("svg");
  const focusId = hoverId || selectedId;
  const rel = focusId ? relatedSet(focusId) : null;

  svg.querySelectorAll(".mm-node").forEach(el => {{
    const id = el.dataset.id;
    const n = nodesById[id];
    const layerOk = activeLayer === "all" || n.layer === activeLayer;
    const searchOk = matchesSearch(n);
    const focusOk = !rel || rel.relNodes.has(id);
    el.classList.toggle("dimmed", !(layerOk && searchOk && focusOk));
    el.classList.toggle("highlighted-node", id === focusId);
  }});
  svg.querySelectorAll(".mm-badge-wrap").forEach(el => {{
    const id = el.dataset.id;
    const n = nodesById[id];
    const layerOk = activeLayer === "all" || n.layer === activeLayer;
    const searchOk = matchesSearch(n);
    const focusOk = !rel || rel.relNodes.has(id);
    el.classList.toggle("dimmed", !(layerOk && searchOk && focusOk));
  }});
  svg.querySelectorAll(".mm-edge").forEach(el => {{
    const idx = el.dataset.idx;
    const fromN = nodesById[el.dataset.from];
    const toN = nodesById[el.dataset.to];
    const layerOk = activeLayer === "all" || fromN.layer === activeLayer || toN.layer === activeLayer;
    const searchOk = !searchQuery || matchesSearch(fromN) || matchesSearch(toN);
    const focusOk = !rel || rel.relEdges.has(idx);
    el.classList.toggle("dimmed", !(layerOk && searchOk && focusOk));
    el.classList.toggle("highlighted-edge", !!(rel && rel.relEdges.has(idx)));
  }});
}}

function renderSidebar() {{
  if (!selectedId || !nodesById[selectedId]) {{
    sidebar.innerHTML = `<div class="empty">${{
      currentLang === "ua"
        ? "Натисніть на будь-який вузол мапи, щоб побачити опис, пов’язані вузли та прямі посилання на треки <code>tracks/01..30</code>."
        : "Click any node to view its description, connected nodes, and direct links to <code>tracks/01..30</code>."
    }}</div>`;
    return;
  }}
  const n = nodesById[selectedId];
  const ls = DATA.layers[n.layer];
  const incoming = DATA.edges.filter(e => e.to === n.id).map(e => nodesById[e.from]);
  const outgoing = DATA.edges.filter(e => e.from === n.id).map(e => nodesById[e.to]);
  const tracks = (n.tracks || []).map(tid => {{
    const fn = DATA.trackMap[tid];
    return fn
      ? `<a href="../../../tracks/${{fn}}" target="_blank">tracks/${{fn}}</a>`
      : `<span class="link-chip">[${{tid}}]</span>`;
  }}).join("");

  const mkList = arr => arr.map(o =>
    `<button class="link-chip" onclick="selectNode('${{o.id}}')">${{t(o.label).replace(/\\n/g, " ")}}</button>`
  ).join("");

  sidebar.innerHTML = `
    <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
      <span class="badge-layer" style="background:${{ls.fill}};color:${{ls.text}};border-color:${{ls.stroke}}">${{t(ls.name)}}</span>
      ${{n.year ? `<span class="badge-layer" style="background:#f1f5f9;color:#475569;border-color:#cbd5e1;font-variant-numeric:tabular-nums">${{n.year}}</span>` : ""}}
    </div>
    <h2>${{t(n.label).replace(/\\n/g, " ")}}</h2>
    ${{t(n.sub) ? `<div style="font-size:12px;color:var(--muted)">${{t(n.sub)}}</div>` : ""}}
    ${{t(n.desc) ? `<div class="desc">${{t(n.desc)}}</div>` : ""}}
    ${{tracks ? `<div><div class="section-title">${{currentLang === "ua" ? "Пов’язані треки" : "Linked Tracks"}}</div><div class="link-list">${{tracks}}</div></div>` : ""}}
    ${{incoming.length ? `<div><div class="section-title">${{currentLang === "ua" ? "Вхідні зв’язки" : "Incoming"}}</div><div class="link-list">${{mkList(incoming)}}</div></div>` : ""}}
    ${{outgoing.length ? `<div><div class="section-title">${{currentLang === "ua" ? "Вихідні зв’язки" : "Outgoing"}}</div><div class="link-list">${{mkList(outgoing)}}</div></div>` : ""}}
  `;
}}

window.selectNode = id => {{
  selectedId = id;
  renderSidebar();
  applyHighlights();
}};

function bindSvg(wrap) {{
  wrap.querySelectorAll(".mm-node").forEach(el => {{
    el.addEventListener("mouseenter", () => {{ hoverId = el.dataset.id; applyHighlights(); }});
    el.addEventListener("mouseleave", () => {{ hoverId = null; applyHighlights(); }});
    el.addEventListener("click", ev => {{
      ev.stopPropagation();
      selectedId = selectedId === el.dataset.id ? null : el.dataset.id;
      renderSidebar();
      applyHighlights();
    }});
  }});
}}
bindSvg(wrapUa);
bindSvg(wrapEn);

stage.addEventListener("click", () => {{ selectedId = null; renderSidebar(); applyHighlights(); }});
let dragging = false, sx = 0, sy = 0;
stage.addEventListener("mousedown", ev => {{
  if (ev.target.closest(".mm-node")) return;
  dragging = true; sx = ev.clientX - tx; sy = ev.clientY - ty;
  stage.classList.add("dragging");
}});
window.addEventListener("mousemove", ev => {{
  if (!dragging) return;
  tx = ev.clientX - sx; ty = ev.clientY - sy; applyTransform();
}});
window.addEventListener("mouseup", () => {{ dragging = false; stage.classList.remove("dragging"); }});
stage.addEventListener("wheel", ev => {{
  ev.preventDefault();
  const rect = stage.getBoundingClientRect();
  const mx = ev.clientX - rect.left, my = ev.clientY - rect.top;
  const factor = ev.deltaY < 0 ? 1.12 : 1 / 1.12;
  const next = Math.max(0.18, Math.min(3.0, scale * factor));
  tx = mx - (mx - tx) * (next / scale);
  ty = my - (my - ty) * (next / scale);
  scale = next;
  applyTransform();
}}, {{ passive: false }});

document.getElementById("zoom-in").onclick = () => {{ scale = Math.min(3, scale * 1.2); applyTransform(); }};
document.getElementById("zoom-out").onclick = () => {{ scale = Math.max(0.18, scale / 1.2); applyTransform(); }};
document.getElementById("reset-view").onclick = fitView;

searchBox.addEventListener("input", () => {{
  searchQuery = searchBox.value.trim();
  applyHighlights();
}});

document.querySelectorAll("#lang-switch button").forEach(btn => {{
  btn.onclick = () => {{
    currentLang = btn.dataset.lang;
    document.querySelectorAll("#lang-switch button").forEach(b => b.classList.toggle("active", b === btn));
    wrapUa.classList.toggle("hidden", currentLang !== "ua");
    wrapEn.classList.toggle("hidden", currentLang !== "en");
    searchBox.placeholder = currentLang === "ua" ? "Пошук вузла / треку..." : "Search node / track...";
    document.getElementById("hint-text").textContent = currentLang === "ua"
      ? "Колесо: масштаб · Перетягування: зсув · Клік: деталі"
      : "Wheel: zoom · Drag: pan · Click: details";
    document.getElementById("link-3d").textContent = currentLang === "ua" ? "3D Хмара →" : "3D Cloud →";
    renderLayerButtons();
    renderSidebar();
    applyHighlights();
  }};
}});

renderLayerButtons();
renderSidebar();
fitView();
window.addEventListener("resize", fitView);
</script>
</body>
</html>
"""


def validate(
    data: dict[str, Any],
    svg_ua: str,
    svg_en: str,
    track_map: dict[str, str],
) -> list[str]:
    errors: list[str] = []
    canvas = data["canvas"]
    width, height = float(canvas["width"]), float(canvas["height"])
    nodes = data["nodes"]
    edges = data["edges"]
    layers = data["layers"]
    nodes_by_id: dict[str, dict[str, Any]] = {}

    for n in nodes:
        nid = n["id"]
        if nid in nodes_by_id:
            errors.append(f"Duplicate node id: {nid}")
        nodes_by_id[nid] = n
        if n["layer"] not in layers:
            errors.append(f"Node '{nid}' references unknown layer '{n['layer']}'")

    # Bounds & track references
    referenced_tracks: set[str] = set()
    for n in nodes:
        nid = n["id"]
        x, y, r = float(n["x"]), float(n["y"]), float(n["r"])
        if x - r < 15 or x + r > width - 15 or y - r < 95 or y + r > height - 125:
            errors.append(
                f"Out of bounds: '{nid}' (x={x}, y={y}, r={r}) "
                f"vs safe box [15..{width-15:.0f}] x [95..{height-125:.0f}]"
            )
        parent = n.get("parent")
        if parent and parent not in nodes_by_id:
            errors.append(f"Node '{nid}' references missing parent '{parent}'")
        for tid in n.get("tracks") or []:
            referenced_tracks.add(tid)
            if track_map and tid not in track_map:
                errors.append(f"Node '{nid}' references missing track ID '{tid}'")

    # Coverage check for all real tracks in tracks_dir
    if track_map:
        missing_cov = sorted(set(track_map.keys()) - referenced_tracks)
        if missing_cov:
            errors.append(f"Uncovered tracks (not linked to any node): {missing_cov}")

    # Edges existence
    for i, e in enumerate(edges):
        for end in ("from", "to"):
            ref = e.get(end)
            if ref not in nodes_by_id:
                errors.append(f"Edge #{i} references missing node '{ref}' in '{end}'")

    # Pairwise collision check for unrelated nodes
    for i in range(len(nodes)):
        a = nodes[i]
        for j in range(i + 1, len(nodes)):
            b = nodes[j]
            if a.get("allow_overlap") or b.get("allow_overlap"):
                continue
            if has_common_ancestor_in_chain(a["id"], b["id"], nodes_by_id):
                continue
            # Also skip siblings sharing exact same non-group parent? No, siblings shouldn't collide unless allow_overlap.
            dist = math.hypot(float(a["x"]) - float(b["x"]), float(a["y"]) - float(b["y"]))
            gap = dist - (float(a["r"]) + float(b["r"]))
            if gap < 8.0:
                errors.append(
                    f"Collision: '{a['id']}' ({a['x']},{a['y']},r={a['r']}) <-> "
                    f"'{b['id']}' ({b['x']},{b['y']},r={b['r']}) gap={gap:.1f}px (need >= 8px)"
                )

    # XML well-formedness check on generated SVGs
    for label, svg_txt in (("UA", svg_ua), ("EN", svg_en)):
        try:
            ET.fromstring(svg_txt)
        except ET.ParseError as exc:
            errors.append(f"SVG {label} XML parse error: {exc}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Render {H_1} declarative mind map JSON -> SVG + HTML")
    parser.add_argument("input_json", type=Path, help="Path to mindmap_vN.json")
    parser.add_argument("--out", type=Path, required=True, help="Output build directory")
    parser.add_argument("--tracks-dir", type=Path, default=None, help="Path to tracks/ directory")
    parser.add_argument("--check", action="store_true", help="Run geometric & referential validation")
    args = parser.parse_args()

    data = json.loads(args.input_json.read_text(encoding="utf-8"))
    track_map = build_track_map(args.tracks_dir)
    svg_ua = render_svg(data, "ua", track_map)
    svg_en = render_svg(data, "en", track_map)
    stem = args.input_json.stem
    viewer_html = render_viewer_html(data, svg_ua, svg_en, track_map, viewer_3d_filename=f"{stem}_3d.html")

    args.out.mkdir(parents=True, exist_ok=True)
    p_ua = args.out / f"{stem}_ua.svg"
    p_en = args.out / f"{stem}_en.svg"
    p_html = args.out / f"{stem}_viewer.html"
    p_ua.write_text(svg_ua, encoding="utf-8")
    p_en.write_text(svg_en, encoding="utf-8")
    p_html.write_text(viewer_html, encoding="utf-8")

    print(f"Generated: {p_ua} ({len(svg_ua)} chars)")
    print(f"Generated: {p_en} ({len(svg_en)} chars)")
    print(f"Generated: {p_html} ({len(viewer_html)} chars)")

    if args.check:
        errors = validate(data, svg_ua, svg_en, track_map)
        if errors:
            print(f"VALIDATION FAILED ({len(errors)} issue(s)):")
            for err in errors:
                print("  -", err)
            return 1
        cov = len({tid for n in data["nodes"] for tid in (n.get("tracks") or [])})
        print(
            f"VALIDATION OK: {len(data['nodes'])} nodes, {len(data['edges'])} edges, "
            f"{cov}/{len(track_map)} tracks covered, 0 collisions, XML valid."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
