#!/usr/bin/env python3
"""
Dark Fleet Radar - ANIMATED problem map (GIF).

The static problem map brought to life for the review demo:
  - a teal feeder vessel keeps her normal lane the whole time
  - the dark ship sails visibly (pings popping), VANISHES at the silent zone
    (expanding red ripple + "AIS OFF" label), the dashed gap draws itself,
    she reappears, flies the loitering loop, then departs
  - final hold-frame shows the full annotated picture

Output: docs/assets/problem-map.gif
Run from repo root:  python tools/make_problem_map_gif.py
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.lines import Line2D
from matplotlib.patches import Circle

NAVY, TEAL, RED = "#0B2545", "#16697A", "#D62828"
LAND, COAST, SEA = "#E9E4DA", "#A9A195", "#F7FAFB"
MUTED, EDGE = "#5C6B73", "#D8DEE2"

LON0, LON1, LAT0, LAT1 = 9.0, 20.8, 53.8, 58.4
FPS, SECS = 10, 26
N = FPS * SECS

PORTS = {
    "Gdansk": (18.65, 54.40), "Rostock": (12.10, 54.09),
    "Copenhagen": (12.59, 55.71), "Aarhus": (10.21, 56.20),
    "Aalborg": (9.92, 57.05), "Gothenburg": (11.97, 57.71),
}
CHOKE = {"Skagen": (10.60, 57.72, 0.55), "Bornholm gap": (15.15, 55.25, 0.62)}

NORMAL_ROUTE = [(18.65, 54.40), (17.6, 54.75), (16.2, 55.05), (14.9, 55.35),
                (13.4, 55.55), (12.2, 55.90), (11.5, 56.55), (11.0, 57.35),
                (10.55, 57.95), (9.8, 58.25)]
DARK_VIS1 = [(12.10, 54.15), (12.9, 54.45), (13.8, 54.75), (14.35, 54.95)]
DARK_GAP = [(14.35, 54.95), (16.05, 55.75)]
DARK_VIS2 = [(16.05, 55.75), (15.60, 56.05), (15.20, 55.75), (15.65, 55.45),
             (16.05, 55.75)]
DARK_VIS3 = [(16.05, 55.75), (14.8, 56.1), (13.2, 56.4), (11.8, 56.75)]


def lerp_path(pts, f):
    """Position + heading at fraction f (0..1) along a polyline."""
    pts = np.asarray(pts, float)
    seg = np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(1))
    d = np.concatenate([[0], np.cumsum(seg)])
    target = f * d[-1]
    i = min(np.searchsorted(d, target), len(pts) - 2)
    t = (target - d[i]) / max(d[i + 1] - d[i], 1e-9)
    p = pts[i] + t * (pts[i + 1] - pts[i])
    hd = math.degrees(math.atan2(pts[i + 1][0] - pts[i][0],
                                 pts[i + 1][1] - pts[i][1]))
    return p, hd


def build_base():
    fig, ax = plt.subplots(figsize=(9.0, 6.75), dpi=95)
    ax.set_facecolor(SEA)
    data = json.load(open("docs/assets/ne_50m_land.geojson", encoding="utf-8"))
    polys = []
    for ft in data["features"]:
        g = ft["geometry"]
        rings = [g["coordinates"][0]] if g["type"] == "Polygon" \
            else [p[0] for p in g["coordinates"]]
        for ring in rings:
            xs = [c[0] for c in ring]; ys = [c[1] for c in ring]
            if min(xs) <= LON1 and max(xs) >= LON0 and min(ys) <= LAT1 and max(ys) >= LAT0:
                ax.fill(xs, ys, color=LAND, zorder=1)
                ax.plot(xs, ys, color=COAST, lw=0.6, zorder=2)
    for name, (cx, cy, r) in CHOKE.items():
        ax.add_patch(Circle((cx, cy), r, fill=False, ls=(0, (4, 3)),
                            ec=RED, lw=1.2, alpha=0.65, zorder=3))
    for name, (px, py) in PORTS.items():
        ax.plot([px], [py], marker="s", ms=5, color=NAVY, zorder=6)
        dx, dy, ha = (0.15, 0.1, "left")
        if name in ("Aarhus", "Aalborg"):
            dx, ha = (-0.15, "right")
        if name == "Rostock":
            dx, dy, ha = (-0.14, -0.06, "right")
        ax.text(px + dx, py + dy, name, fontsize=8.5, color="#2B2D42",
                fontweight="bold", ha=ha, zorder=6)
    ax.text(11.4, 56.05, "KATTEGAT", fontsize=8, color=MUTED, rotation=52,
            ha="center", style="italic")
    ax.text(17.3, 54.55, "BALTIC SEA", fontsize=8.5, color=MUTED,
            style="italic", ha="center")
    ax.set_title("The dark-ship problem in the Danish straits",
                 fontsize=13, fontweight="bold", color=NAVY, pad=10, loc="left")
    ax.text(0, 1.012, "Dark Fleet Radar  ·  animated illustration - watch the tanker go silent",
            transform=ax.transAxes, fontsize=8, color=MUTED)
    ax.set_xlim(LON0, LON1); ax.set_ylim(LAT0, LAT1)
    ax.set_aspect(1.0 / math.cos(math.radians(56.0)))
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color(EDGE)
    return fig, ax


def main():
    fig, ax = build_base()
    ax.set_facecolor(SEA)

    # static full routes, faint
    nr = np.asarray(NORMAL_ROUTE)
    ax.plot(nr[:, 0], nr[:, 1], color=TEAL, lw=1.2, alpha=0.35, zorder=4)

    ship_marker = dict(marker=(3, 0, 0), ms=11, mew=1.6)
    teal_ship, = ax.plot([], [], color=TEAL, ls="none", zorder=7, **ship_marker)
    dark_ship, = ax.plot([], [], color=NAVY, ls="none", zorder=8, **ship_marker)
    teal_trail, = ax.plot([], [], color=TEAL, lw=2.0, alpha=0.85, zorder=5)
    dark_trail, = ax.plot([], [], color=NAVY, lw=2.4, zorder=5)
    gap_line, = ax.plot([], [], color=RED, lw=2.2, ls=(0, (4, 3)), zorder=5)
    ripples = [ax.plot([], [], color=RED, lw=1.4, alpha=0.0, zorder=6)[0]
               for _ in range(3)]
    off_label = ax.text(14.55, 53.98, "", fontsize=11, fontweight="bold",
                        color=RED, zorder=9)
    loiter_label = ax.text(16.6, 56.45, "", fontsize=9, color=NAVY, zorder=9)
    star, = ax.plot([], [], marker="*", ms=0, color=RED, mec="white",
                    mew=0.8, zorder=9)
    ping_layer = ax.scatter([], [], s=14, color=NAVY, zorder=5.5)
    teal_pings = []
    dark_pings = []

    # phase boundaries (fraction of total frames)
    P1, P2, P3, P4, P5 = 0.10, 0.32, 0.52, 0.72, 0.93

    def update(frame):
        f = frame / N

        # normal vessel: loops the whole time
        nf = (f * 1.6) % 1.0
        pos, hd = lerp_path(NORMAL_ROUTE, nf)
        teal_ship.set_data([pos[0]], [pos[1]])
        teal_ship.set_marker((3, 0, hd - 90))
        pts = [lerp_path(NORMAL_ROUTE, u)[0] for u in np.linspace(0, nf, 40)]
        teal_trail.set_data([p[0] for p in pts], [p[1] for p in pts])
        if frame % 9 == 0:
            teal_pings.append(pos)

        # dark vessel phases
        if f < P1:                      # visible leg 1
            q = f / P1
            pos, hd = lerp_path(DARK_VIS1, q)
            dark_ship.set_data([pos[0]], [pos[1]])
            dark_ship.set_marker((3, 0, hd - 90))
            trail = np.asarray(DARK_VIS1)
            dark_trail.set_data(trail[:max(2, int(q * len(trail))) + 1, 0],
                                trail[:max(2, int(q * len(trail))) + 1, 1])
            if frame % 6 == 0:
                dark_pings.append(pos)
        elif f < P2:                    # AIS OFF - ripple + label + gap draws
            dark_ship.set_data([], [])
            q = (f - P1) / (P2 - P1)
            g0, g1 = np.asarray(DARK_GAP)
            cur = g0 + q * (g1 - g0)
            gap_line.set_data([g0[0], cur[0]], [g0[1], cur[1]])
            gp = (g0 + g1) / 2
            star.set_data([gp[0]], [gp[1]])
            star.set_markersize(4 + 13 * min(1.0, q * 2))
            off_label.set_text("AIS OFF  ·  14 h" if q > 0.12 else "")
            for i, rp in enumerate(ripples):
                rq = (q * 1.6 - i * 0.35) % 1.0
                r = 0.12 + 0.55 * rq
                th = np.linspace(0, 2 * np.pi, 40)
                rp.set_data(g0[0] + r * np.cos(th), g0[1] + r * np.sin(th) *
                            1.55)   # aspect stretch
                rp.set_alpha(0.8 * max(0.0, 1 - rq))
        elif f < P3:                    # reappears + loiter loop
            q = (f - P2) / (P3 - P2)
            path = DARK_VIS2
            pos, hd = lerp_path(path, q)
            dark_ship.set_data([pos[0]], [pos[1]])
            dark_ship.set_marker((3, 0, hd - 90))
            pts = [lerp_path(path, u)[0] for u in np.linspace(0, q, 30)]
            dark_trail.set_data([p[0] for p in pts], [p[1] for p in pts])
            if frame % 5 == 0:
                dark_pings.append(pos)
            if q > 0.5:
                loiter_label.set_text("reappears, loiters 6 h\n(rendezvous?)")
        elif f < P4:                    # departs north
            q = (f - P3) / (P4 - P3)
            pos, hd = lerp_path(DARK_VIS3, q)
            dark_ship.set_data([pos[0]], [pos[1]])
            dark_ship.set_marker((3, 0, hd - 90))
            pts = [lerp_path(path, 1.0)[0] for path in [DARK_VIS2]] + \
                  [lerp_path(DARK_VIS3, u)[0] for u in np.linspace(0, q, 30)]
            dark_trail.set_data([p[0] for p in pts], [p[1] for p in pts])
        else:                           # hold
            pass

        if teal_pings:
            tp = np.asarray(teal_pings)
            ax.scatter(tp[:, 0], tp[:, 1], s=9, color=TEAL, alpha=0.75, zorder=5.5)
        if dark_pings:
            dp = np.asarray(dark_pings)
            ax.scatter(dp[:, 0], dp[:, 1], s=14, color=NAVY, zorder=5.5)
        return []

    anim = FuncAnimation(fig, update, frames=N, blit=False)
    anim.save("docs/assets/problem-map.gif", writer=PillowWriter(fps=FPS),
              savefig_kwargs={"facecolor": "white"})
    size = os.path.getsize("docs/assets/problem-map.gif") / 1e6
    print(f"wrote docs/assets/problem-map.gif ({size:.1f} MB, {N} frames)")


if __name__ == "__main__":
    main()
