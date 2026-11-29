#!/usr/bin/env python3
"""Create readable SVG charts from the latest real run of each workload variant."""
import csv
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "plots"
OUT.mkdir(exist_ok=True)
rows = list(csv.DictReader((ROOT / "dataset.csv").open()))

# The CSV is an append-only run history. Keep only each variant's newest sample
# for display so repeated app runs do not create duplicate bars or crowded labels.
latest = {}
for row in rows:
    latest[row["workload"]] = row
class_order = {"COMPUTE": 0, "MEMORY": 1, "BRANCH": 2}
samples = sorted(latest.values(), key=lambda r: (class_order.get(r["label"], 9), int(r["workload"].rsplit("_", 1)[-1])))
COLORS = {"COMPUTE": "#4779A4", "MEMORY": "#167C80", "BRANCH": "#DF9B58"}


def chart(field, title, filename, percent=False):
    width, height = 1040, 500
    left, right, top, baseline = 90, 35, 68, 365
    chart_width = width - left - right
    chart_height = baseline - top
    gap = chart_width / len(samples) if samples else chart_width
    bar_width = min(54, gap * 0.58)
    values = [float(r[field]) * (100 if percent else 1) for r in samples]
    maximum = max(values, default=0) or 1
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           f'<text x="{left}" y="36" font-family="sans-serif" font-size="24" font-weight="600" fill="#112e3b">{escape(title)}</text>',
           f'<line x1="{left}" y1="{baseline}" x2="{width-right}" y2="{baseline}" stroke="#b8c9ce" stroke-width="2"/>']
    for i, (row, value) in enumerate(zip(samples, values)):
        center = left + gap * (i + 0.5)
        bar_height = chart_height * value / maximum
        x = center - bar_width / 2
        y = baseline - bar_height
        color = COLORS.get(row["label"], "#4779A4")
        svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" height="{bar_height:.1f}" rx="4" fill="{color}"/>')
        label = f'{value:.2f}%' if percent else f'{value:.2f}'
        svg.append(f'<text x="{center:.1f}" y="{max(top+16,y-9):.1f}" text-anchor="middle" font-family="sans-serif" font-size="13" fill="#1d3440">{label}</text>')
        short = row["workload"].replace("_", " ")
        svg.append(f'<text x="{center:.1f}" y="{baseline+24}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#425a65">{escape(short)}</text>')
    legend_y = 445
    for i, label in enumerate(("COMPUTE", "MEMORY", "BRANCH")):
        x = width / 2 - 215 + i * 150
        svg.append(f'<rect x="{x}" y="{legend_y}" width="14" height="14" rx="3" fill="{COLORS[label]}"/>')
        svg.append(f'<text x="{x+21}" y="{legend_y+12}" font-family="sans-serif" font-size="13" fill="#425a65">{label}</text>')
    svg.append(f'<text x="{left}" y="{height-15}" font-family="sans-serif" font-size="12" fill="#6b7f87">Latest recorded simulation for each of {len(samples)} unique workload variants</text>')
    svg.append('</svg>')
    (OUT / filename).write_text('\n'.join(svg))


chart("CPI", "CPI by workload", "cpi.svg")
chart("dcache_miss_rate", "L1 D-cache miss rate by workload", "dcache_miss_rate.svg", percent=True)
print(f"Created plots for {len(samples)} unique workload variants using their latest run records.")
