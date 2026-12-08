#!/usr/bin/env python3
"""
Dark Fleet Radar - problem illustration map.

A real-coastline map of the Danish straits / SW Baltic (Natural Earth 50m)
showing the ports and chokepoints from src/main/resources/ports.csv, plus a
synthetic illustration of THE problem: a vessel that switches off its AIS
transponder near a choke point, reappears, and loiters at a rendezvous.

Outputs: docs/assets/problem-map.png (deck/report) and .pdf (vector, report).
Run from repo root:  python tools/make_problem_map.py
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.lines import Line2D

NAVY, TEAL, RED = "#0B2545", "#16697A", "#D62828"
LAND, COAST, SEA = "#E9E4DA", "#A9A195", "#F7FAFB"
MUTED = "#5C6B73"

LON0, LON1, LAT0, LAT1 = 9.0, 20.8, 53.8, 58.4

# ports from src/main/resources/ports.csv (subset that fits this frame)
PORTS = {
    "Gdansk": (18.65, 54.40), "Rostock": (12.10, 54.09),
    "Copenhagen": (12.59, 55.71), "Aarhus": (10.21, 56.20),
    "Aalborg": (9.92, 57.05), "Gothenburg": (11.97, 57.71),
}
CHOKE = {  # dashed patrol circles
    "Skagen": (10.60, 57.72, 0.55),
    "Bornholm gap": (15.15, 55.25, 0.62),
}

# synthetic vessel tracks (illustrative, on real geography, open water only)
NORMAL_ROUTE = [(18.65, 54.40), (17.6, 54.75), (16.2, 55.05), (14.9, 55.35),
                (13.4, 55.55), (12.2, 55.90), (11.5, 56.55), (11.0, 57.35),
                (10.55, 57.95), (9.8, 58.25)]
DARK_VIS1 = [(12.10, 54.15), (12.9, 54.45), (13.8, 54.75), (14.35, 54.95)]
DARK_GAP = [(14.35, 54.95), (16.05, 55.75)]           # transponder OFF
DARK_VIS2 = [(16.05, 55.75), (15.60, 56.05), (15.20, 55.75), (15.65, 55.45),
             (16.05, 55.75)]                            # loitering loop
DARK_VIS3 = [(16.05, 55.75), (14.8, 56.1), (13.2, 56.4), (11.8, 56.75)]


def land_polygons():
    path = os.path.join("docs", "assets", "ne_50m_land.geojson")
    if not os.path.exists(path):
        raise SystemExit("coastline missing - download ne_50m_land first "
                         "(see docs/assets); this script keeps it out of Git")
    data = json.load(open(path, encoding="utf-8"))
    polys = []
    for f in data["features"]:
        g = f["geometry"]
        if g["type"] == "Polygon":
            polys.append(g["coordinates"][0])
        elif g["type"] == "MultiPolygon":
            polys.extend(p[0] for p in g["coordinates"])
    # keep only rings intersecting the frame (fast bbox test)
    out = []
    for ring in polys:
        xs = [c[0] for c in ring]; ys = [c[1] for c in ring]
        if min(xs) <= LON1 and max(xs) >= LON0 and min(ys) <= LAT1 and max(ys) >= LAT0:
            out.append(ring)
    return out


def main():
    fig, ax = plt.subplots(figsize=(10, 7.5), dpi=200)
    ax.set_facecolor(SEA)

    for ring in land_polygons():
        ax.fill([c[0] for c in ring], [c[1] for c in ring],
                color=LAND, zorder=1)
        ax.plot([c[0] for c in ring], [c[1] for c in ring],
                color=COAST, lw=0.6, zorder=2)

    # chokepoint patrol circles
    for name, (cx, cy, r) in CHOKE.items():
        ax.add_patch(Circle((cx, cy), r, fill=False, ls=(0, (4, 3)),
                            ec=RED, lw=1.2, alpha=0.65, zorder=3))

    # normal background traffic lane
    nx = [p[0] for p in NORMAL_ROUTE]; ny = [p[1] for p in NORMAL_ROUTE]
    ax.plot(nx, ny, color=TEAL, lw=2.0, alpha=0.85, zorder=4)

    # the dark ship
    def leg(track, **kw):
        ax.plot([p[0] for p in track], [p[1] for p in track], zorder=5, **kw)
    leg(DARK_VIS1, color=NAVY, lw=2.6)
    leg(DARK_GAP, color=RED, lw=2.2, ls=(0, (4, 3)))
    leg(DARK_VIS2, color=NAVY, lw=2.2)
    leg(DARK_VIS3, color=NAVY, lw=2.6)

    # markers at gap midpoint + start/end dots
    gx = sum(p[0] for p in DARK_GAP) / 2; gy = sum(p[1] for p in DARK_GAP) / 2
    ax.plot([gx], [gy], marker="*", ms=17, color=RED, mec="white",
            mew=0.8, zorder=7)
    ax.plot([DARK_VIS1[0][0]], [DARK_VIS1[0][1]], marker="o", ms=6,
            color=NAVY, mec="white", mew=0.8, zorder=7)

    # annotations
    ax.annotate("AIS OFF  ·  14 h", xy=(gx, gy), xytext=(17.4, 54.30),
                fontsize=10.5, fontweight="bold", color=RED,
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.1),
                zorder=8)
    ax.annotate("reappears, loiters 6 h\n(rendezvous?)", xy=(15.60, 55.98),
                xytext=(17.5, 56.75), fontsize=9, color=NAVY,
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.0),
                zorder=8)
    ax.annotate("Skagen choke point", xy=(10.45, 58.0), xytext=(11.0, 58.22),
                fontsize=8.5, color=RED, alpha=0.9)
    ax.text(11.4, 56.05, "KATTEGAT", fontsize=8, color=MUTED,
            rotation=52, ha="center", style="italic")
    ax.text(17.3, 54.55, "BALTIC SEA", fontsize=8.5, color=MUTED,
            style="italic", ha="center")

    # ports
    for name, (px, py) in PORTS.items():
        ax.plot([px], [py], marker="s", ms=5, color=NAVY, zorder=6)
        dx, dy, ha = (0.15, 0.1, "left")
        if name in ("Aarhus", "Aalborg"):
            dx, ha = (-0.15, "right")
        if name == "Rostock":                 # keep label off the dark-ship track
            dx, dy, ha = (-0.14, -0.06, "right")
        ax.text(px + dx, py + dy, name, fontsize=8.5, color="#2B2D42",
                fontweight="bold", ha=ha, zorder=6)

    # legend + title
    handles = [
        Line2D([], [], color=TEAL, lw=2, label="normal traffic lane"),
        Line2D([], [], color=NAVY, lw=2.4, label="vessel, AIS visible"),
        Line2D([], [], color=RED, lw=2, ls=(0, (4, 3)),
               label="transponder switched off"),
        Line2D([], [], color="none", marker="s", ms=5, mfc=NAVY, mec=NAVY,
               label="major port (ports.csv)"),
        Line2D([], [], color=RED, lw=1.2, ls=(0, (4, 3)),
               label="monitored choke point"),
    ]
    ax.legend(handles=handles, loc="lower left", fontsize=7.8,
              frameon=True, framealpha=0.95, edgecolor="#D8DEE2")

    fig.suptitle("The dark-ship problem in the Danish straits",
                 fontsize=13, fontweight="bold", color=NAVY, x=0.010,
                 ha="left", y=0.985)
    ax.set_title("Dark Fleet Radar  ·  synthetic illustration on real coastlines and ports",
                 fontsize=8, color=MUTED, pad=6, loc="left")

    ax.set_xlim(LON0, LON1); ax.set_ylim(LAT0, LAT1)
    ax.set_aspect(1.0 / math.cos(math.radians(56.0)))
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#D8DEE2")

    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join("docs", "assets", f"problem-map.{ext}"),
                    bbox_inches="tight", facecolor="white")
    print("wrote docs/assets/problem-map.png + .pdf")


if __name__ == "__main__":
    main()
