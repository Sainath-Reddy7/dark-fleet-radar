#!/usr/bin/env python3
"""
Dark Fleet Radar - ANIMATED detection-cases sheet (GIF).

All four cases brought to life, one moving ship per panel:
  CASE 1  normal feeder vessel cruises her lane, pings popping evenly
  CASE 2  tanker sails -> VANISHES (red ripple, AIS OFF label, dashed gap
          draws itself) -> reappears and continues
  CASE 3  tanker approaches -> flies the loitering circle next to her
          unregistered partner -> departs
  CASE 4  cargo ship crawls (reported SOG 2 kn) -> TELEPORTS (red arrow,
          "68 km in 0.5 h") -> continues fast

Output: docs/assets/cases-diagram.gif
Run from repo root:  python tools/make_cases_gif.py
"""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Circle

NAVY, TEAL, RED, GREEN = "#0B2545", "#16697A", "#D62828", "#5B8C5A"
SEA, INK, MUTED, EDGE = "#F7FAFB", "#2B2D42", "#5C6B73", "#C6CFD4"
SHIP_GREY = "#6B7A85"

FPS, SECS = 8, 26
N = FPS * SECS


def rot(deg):
    r = np.radians(deg)
    return np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])


def lerp_path(pts, f):
    pts = np.asarray(pts, float)
    seg = np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(1))
    d = np.concatenate([[0], np.cumsum(seg)])
    target = min(max(f, 0.0), 1.0) * d[-1]
    i = min(np.searchsorted(d, target), len(pts) - 2)
    t = (target - d[i]) / max(d[i + 1] - d[i], 1e-9)
    p = pts[i] + t * (pts[i + 1] - pts[i])
    hd = math.degrees(math.atan2(pts[i + 1][0] - pts[i][0],
                                 pts[i + 1][1] - pts[i][1]))
    return p, hd


def panel(ax, case_no, title, det, metric, status, status_col):
    ax.set_facecolor(SEA)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color(EDGE)
    ax.set_xlim(0, 100); ax.set_ylim(0, 76)
    ax.text(3, 70, f"CASE {case_no}", fontsize=9, fontweight="bold", color=MUTED)
    ax.text(3, 64.4, title, fontsize=11.5, fontweight="bold", color=NAVY)
    ax.text(97, 70, det, fontsize=8.5, color=TEAL, ha="right", fontweight="bold")
    ax.text(97, 64.8, metric, fontsize=7.5, color=MUTED, ha="right")
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((62.5, 3.5), 34.5, 7.5,
                boxstyle="round,pad=0.6,rounding_size=2",
                fc="white", ec=status_col, lw=1.1))
    ax.text(80, 7.2, status, fontsize=8.5, fontweight="bold",
            color=status_col, ha="center", va="center")
    for gy in (14, 26, 38, 50, 62):
        ax.plot([8, 92], [gy, gy + 2.5], color="#DCE7EA", lw=0.8, zorder=1)


def static_partner(ax):
    """The unregistered partner vessel holding station in case 3."""
    hull = np.array([(-1.7, -0.42), (-1.3, -0.58), (0.9, -0.58), (1.9, 0.0),
                     (0.9, 0.58), (-1.3, 0.58), (-1.7, 0.42)]) * 2.4
    deck = np.array([(-1.25, -0.34), (-1.25, 0.34), (-0.35, 0.34),
                     (-0.35, -0.34)]) * 2.4
    hull, deck = hull @ rot(90).T, deck @ rot(90).T
    ax.add_patch(plt.Polygon(hull, closed=True, fc="white", ec=SHIP_GREY,
                 lw=1.4, zorder=6, joinstyle="round"))
    ax.add_patch(plt.Polygon(deck, closed=True, fc=SHIP_GREY, ec="none", zorder=7))
    ax.text(63, 47.5, "unregistered partner", fontsize=7.5, color=SHIP_GREY,
            ha="center", style="italic", zorder=7)


# ---------------- paths (same as the static sheet) ----------------
R1 = [(8, 22), (26, 28), (44, 40), (60, 48), (78, 46), (92, 38)]
V1 = [(8, 46), (20, 42), (32, 36), (40, 30)]
G2 = [(40, 30), (66, 22)]
V2 = [(66, 22), (80, 26), (92, 32)]
_th = np.linspace(np.pi * 0.75, np.pi * 2.55, 40)
LOOP = np.column_stack([46 + 11 * np.cos(_th), 30 + 11 * np.sin(_th)])
APP = [(8, 52), (22, 44), (34, 36)]
DEP = [(58, 24), (72, 18), (88, 14)]
SLOW = [(8, 30), (20, 31.5), (32, 33), (44, 34.5)]
JSRC, JDST = (44, 34.5), (74, 50)
FAST = [(74, 50), (86, 54), (94, 56)]

# phases
P1, P2, P3, P4, P5 = 0.10, 0.32, 0.52, 0.72, 0.93


def main():
    fig, axes = plt.subplots(2, 2, figsize=(11.2, 8.4), dpi=75)
    (a1, a2), (a3, a4) = axes

    panel(a1, 1, "Normal traffic  (baseline)", "no detector fires",
          "steady SOG ~14 kn", "NO ALERTS", GREEN)
    panel(a2, 2, "Dark ship  -  AIS switched off", "DarkGapDetector",
          "metric: gap_hours > 6", "ALERT  ·  gap 14 h", RED)
    panel(a3, 3, "Loitering  -  offshore rendezvous", "LoiteringDetector",
          "metric: loiter_min > 120", "ALERT  ·  6.2 h", RED)
    panel(a4, 4, "Position jump  -  implied speed", "SpeedAnomalyDetector",
          "metric: delta_kn > 8", "ALERT  ·  +26 kn", RED)

    # silent zone band (case 2) + loiter circle (case 3) - static
    a2.add_patch(plt.Rectangle((40, 8), 26, 56, fc="#FBECEC", ec="none", zorder=2))
    a2.text(53, 60.5, "silent zone", fontsize=7.5, color=RED, alpha=0.75,
            ha="center", style="italic", zorder=3)
    a3.add_patch(Circle((46, 30), 15.5, fill=False, ls=(0, (4, 3)),
                 ec=RED, lw=1.1, alpha=0.7, zorder=3))
    static_partner(a3)

    mk = dict(marker=(3, 0, 0), ms=10, mew=1.5)

    # case 1 artists
    s1, = a1.plot([], [], color=TEAL, ls="none", zorder=7, **mk)
    tr1, = a1.plot([], [], color=TEAL, lw=2.2, alpha=0.85, zorder=4)
    # case 2 artists
    s2, = a2.plot([], [], color=NAVY, ls="none", zorder=8, **mk)
    tr2a, = a2.plot([], [], color=NAVY, lw=2.4, zorder=5)
    gl2, = a2.plot([], [], color=RED, lw=2.1, ls=(0, (4, 3)), zorder=5)
    tr2b, = a2.plot([], [], color=NAVY, lw=2.4, zorder=5)
    rip2 = [a2.plot([], [], color=RED, lw=1.3, alpha=0.0, zorder=6)[0] for _ in range(3)]
    lab2 = a2.text(47, 10.5, "", fontsize=10, fontweight="bold", color=RED, zorder=9)
    star2, = a2.plot([], [], marker="*", ms=0, color=RED, mec="white", mew=0.7, zorder=9)
    # case 3 artists
    s3, = a3.plot([], [], color=NAVY, ls="none", zorder=8, **mk)
    tr3, = a3.plot([], [], color=NAVY, lw=2.2, zorder=5)
    lab3 = a3.text(50, 8.5, "", fontsize=9, color=NAVY, zorder=9)
    # case 4 artists
    s4, = a4.plot([], [], color=NAVY, ls="none", zorder=8, **mk)
    tr4a, = a4.plot([], [], color=NAVY, lw=2.4, zorder=5)
    tr4b, = a4.plot([], [], color=NAVY, lw=2.4, zorder=5)
    ar4 = a4.annotate("", xy=JDST, xytext=JSRC, zorder=6, alpha=0.0,
                      arrowprops=dict(arrowstyle="-|>", color=RED, lw=2.2,
                                      mutation_scale=16))
    lab4a = a4.text(58.5, 45.5, "", fontsize=8.5, color=RED,
                    fontweight="bold", rotation=27, zorder=9)
    lab4b = a4.text(60, 36, "", fontsize=8.5, color=INK, zorder=9)

    pings1, pings2, pings3, pings4 = [], [], [], []

    def setship(artist, pos, hd, color):
        artist.set_data([pos[0]], [pos[1]])
        artist.set_marker((3, 0, hd - 90))

    def update(frame):
        f = frame / N

        # ---- case 1: continuous cruise
        nf = (f * 1.5) % 1.0
        pos, hd = lerp_path(R1, nf)
        setship(s1, pos, hd, TEAL)
        pts = [lerp_path(R1, u)[0] for u in np.linspace(0, nf, 30)]
        tr1.set_data([p[0] for p in pts], [p[1] for p in pts])
        if frame % 9 == 0:
            pings1.append(pos)
        if pings1:
            a1.scatter(*np.asarray(pings1).T, s=9, color=TEAL, alpha=0.8, zorder=5.5)

        # ---- case 2: dark gap
        if f < P1:
            q = f / P1
            pos, hd = lerp_path(V1, q)
            setship(s2, pos, hd, NAVY)
            pts = [lerp_path(V1, u)[0] for u in np.linspace(0, q, 20)]
            tr2a.set_data([p[0] for p in pts], [p[1] for p in pts])
            if frame % 6 == 0:
                pings2.append(pos)
        elif f < P2:
            s2.set_data([], [])
            q = (f - P1) / (P2 - P1)
            g0, g1 = np.asarray(G2)
            cur = g0 + q * (g1 - g0)
            gl2.set_data([g0[0], cur[0]], [g0[1], cur[1]])
            gp = (g0 + g1) / 2
            star2.set_data([gp[0]], [gp[1]])
            star2.set_markersize(4 + 12 * min(1, q * 2))
            lab2.set_text("AIS OFF  ·  14 h" if q > 0.12 else "")
            for i, rp in enumerate(rip2):
                rq = (q * 1.6 - i * 0.35) % 1.0
                r = 2 + 9 * rq
                th = np.linspace(0, 2 * np.pi, 40)
                rp.set_data(g0[0] + r * np.cos(th), g0[1] + r * np.sin(th))
                rp.set_alpha(0.85 * max(0.0, 1 - rq))
        elif f < P5:
            q = (f - P2) / (P5 - P2)
            pos, hd = lerp_path(V2, q)
            setship(s2, pos, hd, NAVY)
            pts = [lerp_path(V2, u)[0] for u in np.linspace(0, q, 20)]
            tr2b.set_data([p[0] for p in pts], [p[1] for p in pts])
            if frame % 6 == 0:
                pings2.append(pos)
        if pings2:
            a2.scatter(*np.asarray(pings2).T, s=12, color=NAVY, zorder=5.5)

        # ---- case 3: approach -> loop -> depart
        if f < P1 + 0.08:
            q = f / (P1 + 0.08)
            pos, hd = lerp_path(APP, q)
            setship(s3, pos, hd, NAVY)
            pts = [lerp_path(APP, u)[0] for u in np.linspace(0, q, 20)]
            tr3.set_data([p[0] for p in pts], [p[1] for p in pts])
        elif f < P4 + 0.06:
            q = (f - P1 - 0.08) / (P4 + 0.06 - P1 - 0.08)
            pos, hd = lerp_path(LOOP, q)
            setship(s3, pos, hd, NAVY)
            pts = [lerp_path(APP, 1)[0]] + \
                  [lerp_path(LOOP, u)[0] for u in np.linspace(0, q, 50)]
            tr3.set_data([p[0] for p in pts], [p[1] for p in pts])
            if q > 0.35:
                lab3.set_text("held r < 1 km for 6.2 h  (STS transfer?)")
        else:
            q = (f - P4 - 0.06) / (1 - P4 - 0.06)
            pos, hd = lerp_path(DEP, q)
            setship(s3, pos, hd, NAVY)
            pts = [lerp_path(APP, 1)[0]] + \
                  [lerp_path(LOOP, u)[0] for u in np.linspace(0, 1, 50)] + \
                  [lerp_path(DEP, u)[0] for u in np.linspace(0, q, 15)]
            tr3.set_data([p[0] for p in pts], [p[1] for p in pts])
        if frame % 7 == 0 and (P1 - 0.02 < f < P4 + 0.02):
            pings3.append(lerp_path(LOOP, (f - P1 - 0.08) / (P4 + 0.06 - P1 - 0.08))[0])
        if pings3:
            a3.scatter(*np.asarray(pings3).T, s=11, color=NAVY, zorder=5.5)

        # ---- case 4: crawl -> teleport -> fast
        if f < 0.40:
            q = f / 0.40
            pos, hd = lerp_path(SLOW, q)
            setship(s4, pos, hd, NAVY)
            pts = [lerp_path(SLOW, u)[0] for u in np.linspace(0, q, 20)]
            tr4a.set_data([p[0] for p in pts], [p[1] for p in pts])
            if frame % 4 == 0:
                pings4.append(pos)
            if q > 0.3:
                lab4b.set_text("reported SOG 2 kn (drifting)")
        elif f < 0.48:
            q = (f - 0.40) / 0.08
            s4.set_data([], [])
            ar4.set_alpha(min(1.0, q * 1.6))
            lab4a.set_text("68 km in 0.5 h" if q > 0.25 else "")
        else:
            q = (f - 0.48) / (1 - 0.48)
            pos, hd = lerp_path(FAST, q)
            setship(s4, pos, hd, NAVY)
            pts = [lerp_path(FAST, u)[0] for u in np.linspace(0, q, 12)]
            tr4b.set_data([p[0] for p in pts], [p[1] for p in pts])
            if frame % 6 == 0:
                pings4.append(pos)
        if pings4:
            a4.scatter(*np.asarray(pings4).T, s=12, color=NAVY, zorder=5.5)
        return []

    fig.suptitle("Dark Fleet Radar  -  the ships and the cases we detect (animated)",
                 fontsize=13, fontweight="bold", color=NAVY, x=0.012,
                 ha="left", y=0.985)
    fig.text(0.012, 0.945, "watch each vessel: healthy cruise, AIS blackout, "
             "rendezvous loiter, impossible jump", fontsize=8.5, color=MUTED)
    fig.tight_layout(rect=(0, 0, 1, 0.94), h_pad=2.2, w_pad=2.4)

    anim = FuncAnimation(fig, update, frames=N, blit=False)
    anim.save("docs/assets/cases-diagram.gif", writer=PillowWriter(fps=FPS),
              savefig_kwargs={"facecolor": "white"})
    import os
    print(f"wrote docs/assets/cases-diagram.gif "
          f"({os.path.getsize('docs/assets/cases-diagram.gif')/1e6:.1f} MB, {N} frames)")


if __name__ == "__main__":
    main()
