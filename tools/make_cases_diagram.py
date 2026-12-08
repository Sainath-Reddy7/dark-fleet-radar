#!/usr/bin/env python3
"""
Dark Fleet Radar - detection cases sheet (standalone drawing, not the deck).

Four panels: the baseline and the three anomaly cases the detectors catch,
drawn as vessel tracks with ship icons, AIS ping dots and detector callouts.

  CASE 1  NORMAL          - steady track, even pings, no alerts (baseline)
  CASE 2  DARK_GAP        - transponder switched off mid-voyage (DarkGapDetector)
  CASE 3  LOITERING       - rendezvous / ship-to-ship transfer (LoiteringDetector)
  CASE 4  SPEED_ANOMALY   - position jump vs reported speed (SpeedAnomalyDetector)

Outputs: docs/assets/cases-diagram.png + .pdf
Run from repo root:  python tools/make_cases_diagram.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon, Circle

NAVY, TEAL, RED, GREEN = "#0B2545", "#16697A", "#D62828", "#5B8C5A"
SEA, LAND = "#F7FAFB", "#E9E4DA"
INK, MUTED, EDGE = "#2B2D42", "#5C6B73", "#C6CFD4"
SHIP_GREY = "#6B7A85"


def rot(deg):
    r = np.radians(deg)
    return np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])


def ship(ax, x, y, heading, color=NAVY, scale=1.0, ghost=False, z=6):
    """Top-down vessel icon: pointed bow, hull, aft superstructure."""
    hull = np.array([(-1.7, -0.42), (-1.3, -0.58), (0.9, -0.58),
                     (1.9, 0.0), (0.9, 0.58), (-1.3, 0.58), (-1.7, 0.42)]) * scale
    deck = np.array([(-1.25, -0.34), (-1.25, 0.34), (-0.35, 0.34),
                     (-0.35, -0.34)]) * scale
    m = rot(heading)
    hull, deck = hull @ m.T, deck @ m.T
    kw = dict(fc="white", ec=color, lw=1.4, zorder=z, joinstyle="round")
    if ghost:
        kw.update(fc="none", ec=RED, lw=1.1, linestyle=(0, (3, 2)), zorder=5)
        ax.add_patch(Polygon(hull, closed=True, **kw))
        return
    ax.add_patch(Polygon(hull, closed=True, **kw))
    ax.add_patch(Polygon(deck, closed=True, fc=color, ec="none", zorder=z + 1))


def pings(ax, pts, color=NAVY, n=8, start=0.12, stop=0.95, z=5, ms=3.2):
    """Evenly spaced AIS ping dots along a polyline."""
    pts = np.asarray(pts, float)
    seg = np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(1))
    d = np.concatenate([[0], np.cumsum(seg)])
    for f in np.linspace(start, stop, n):
        i = np.searchsorted(d, f * d[-1]) - 1
        i = min(max(i, 0), len(pts) - 2)
        t = (f * d[-1] - d[i]) / max(d[i + 1] - d[i], 1e-9)
        p = pts[i] + t * (pts[i + 1] - pts[i])
        ax.plot([p[0]], [p[1]], marker="o", ms=ms, color=color, zorder=z)


def track(ax, pts, **kw):
    pts = np.asarray(pts, float)
    ax.plot(pts[:, 0], pts[:, 1], zorder=4, **kw)


def panel(ax, case_no, title, det, metric, status, status_col):
    ax.set_facecolor(SEA)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color(EDGE)
    ax.set_xlim(0, 100); ax.set_ylim(0, 76)
    ax.text(3, 70, f"CASE {case_no}", fontsize=9, fontweight="bold",
            color=MUTED)
    ax.text(3, 64.4, title, fontsize=11.5, fontweight="bold", color=NAVY)
    ax.text(97, 70, det, fontsize=8.5, color=TEAL, ha="right",
            fontweight="bold")
    ax.text(97, 64.8, metric, fontsize=7.5, color=MUTED, ha="right")
    ax.add_patch(FancyBboxPatch((62.5, 3.5), 34.5, 7.5,
                boxstyle="round,pad=0.6,rounding_size=2",
                fc="white", ec=status_col, lw=1.1))
    ax.text(80, 7.2, status, fontsize=8.5, fontweight="bold",
            color=status_col, ha="center", va="center")


def main():
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 9.4), dpi=200)
    (a1, a2), (a3, a4) = axes

    # ---------------- CASE 1: normal baseline ----------------
    panel(a1, 1, "Normal traffic  (baseline)", "no detector fires",
          "steady SOG ~14 kn", "NO ALERTS", GREEN)
    # simple sea texture: faint horizontal drift lines
    for gy in (14, 26, 38, 50, 62):
        a1.plot([8, 92], [gy, gy + 2.5], color="#DCE7EA", lw=0.8, zorder=1)
    route = [(8, 22), (26, 28), (44, 40), (60, 48), (78, 46), (92, 38)]
    track(a1, route, color=TEAL, lw=2.4)
    pings(a1, route, color=TEAL, n=9)
    ship(a1, 92, 38, heading=40, color=TEAL)
    a1.text(10, 13.5, "MV ENSO  ·  container feeder  ·  MMSI 219006141",
            fontsize=8, color=MUTED)
    a1.annotate("even ping spacing = transponder healthy", xy=(44, 40),
                xytext=(28, 51), fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.9))

    # ---------------- CASE 2: dark gap ----------------
    panel(a2, 2, "Dark ship  -  AIS switched off", "DarkGapDetector",
          "metric: gap_hours > 6", "ALERT  ·  gap 14 h", RED)
    for gy in (14, 26, 38, 50, 62):
        a2.plot([8, 92], [gy, gy + 2.5], color="#DCE7EA", lw=0.8, zorder=1)
    # silent zone band
    a2.add_patch(plt.Rectangle((40, 8), 26, 56, fc="#FBECEC", ec="none",
                 zorder=2))
    a2.text(53, 60.5, "silent zone", fontsize=7.5, color=RED, alpha=0.75,
            ha="center", style="italic", zorder=3)
    vis1 = [(8, 46), (20, 42), (32, 36), (40, 30)]
    gap = [(40, 30), (66, 22)]
    vis2 = [(66, 22), (80, 26), (92, 32)]
    track(a2, vis1, color=NAVY, lw=2.4)
    pings(a2, vis1, color=NAVY, n=5)
    track(a2, gap, color=RED, lw=2.2, ls=(0, (4, 3)))
    track(a2, vis2, color=NAVY, lw=2.4)
    pings(a2, vis2, color=NAVY, n=4)
    ship(a2, 8, 46, heading=-25, color=NAVY)
    ship(a2, 53, 26, heading=-20, ghost=True)      # unseen ghost ship
    ship(a2, 92, 32, heading=20, color=NAVY)
    a2.plot([53], [26], marker="*", ms=15, color=RED, mec="white",
            mew=0.8, zorder=7)
    a2.annotate("last ping  02:10", xy=(40, 30), xytext=(16, 24),
                fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.9))
    a2.annotate("resurfaces 16:20, 96 km away", xy=(66, 22), xytext=(44, 17),
                fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.9))
    a2.text(10, 13.5, "MT NORDIC STAR  ·  product tanker  ·  MMSI 265831xxx",
            fontsize=8, color=MUTED)

    # ---------------- CASE 3: loitering / rendezvous ----------------
    panel(a3, 3, "Loitering  -  offshore rendezvous", "LoiteringDetector",
          "metric: loiter_min > 120", "ALERT  ·  6.2 h", RED)
    for gy in (14, 26, 38, 50, 62):
        a3.plot([8, 92], [gy, gy + 2.5], color="#DCE7EA", lw=0.8, zorder=1)
    approach = [(8, 52), (22, 44), (34, 36)]
    theta = np.linspace(np.pi * 0.75, np.pi * 2.55, 40)   # loop
    loop = np.column_stack([46 + 11 * np.cos(theta),
                            30 + 11 * np.sin(theta)])
    depart = [(58, 24), (72, 18), (88, 14)]
    track(a3, approach, color=NAVY, lw=2.4)
    pings(a3, approach, color=NAVY, n=4)
    track(a3, loop, color=NAVY, lw=2.2)
    pings(a3, loop, color=NAVY, n=10)
    track(a3, depart, color=NAVY, lw=2.4)
    pings(a3, depart, color=NAVY, n=3)
    ship(a3, 8, 52, heading=-38, color=NAVY)
    ship(a3, loop[-1][0], loop[-1][1], heading=-30, color=NAVY)
    # partner vessel holding station alongside
    ship(a3, 63, 40, heading=90, color=SHIP_GREY)
    a3.text(63, 47.5, "unregistered partner", fontsize=7.5, color=SHIP_GREY,
            ha="center", style="italic")
    a3.add_patch(Circle((46, 30), 15.5, fill=False, ls=(0, (4, 3)),
                 ec=RED, lw=1.1, alpha=0.7, zorder=3))
    a3.annotate("ship-to-ship transfer?", xy=(54.5, 38), xytext=(13, 21),
                fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.9))
    a3.annotate("held r < 1 km for 6.2 h", xy=(34, 22), xytext=(44, 7),
                fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.9))
    a3.text(10, 13.5, "MT BALTICA  ·  chemical tanker  ·  MMSI 265712xxx",
            fontsize=8, color=MUTED)

    # ---------------- CASE 4: speed anomaly / spoofing ----------------
    panel(a4, 4, "Position jump  -  implied speed", "SpeedAnomalyDetector",
          "metric: delta_kn > 8", "ALERT  ·  +26 kn", RED)
    for gy in (14, 26, 38, 50, 62):
        a4.plot([8, 92], [gy, gy + 2.5], color="#DCE7EA", lw=0.8, zorder=1)
    slow = [(8, 30), (20, 31.5), (32, 33), (44, 34.5)]
    jump_src, jump_dst = (44, 34.5), (74, 50)
    fast = [(74, 50), (86, 54), (94, 56)]
    track(a4, slow, color=NAVY, lw=2.4)
    pings(a4, slow, color=NAVY, n=4)
    track(a4, fast, color=NAVY, lw=2.4)
    pings(a4, fast, color=NAVY, n=3)
    track(a4, [jump_src, jump_dst], color=RED, lw=2.0, ls=(0, (4, 3)))
    ship(a4, 8, 30, heading=8, color=NAVY)
    ship(a4, 94, 56, heading=18, color=NAVY)
    a4.annotate("", xy=jump_dst, xytext=jump_src, zorder=6,
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=2.0,
                                mutation_scale=15))
    a4.text(58.5, 45.5, "68 km in 0.5 h", fontsize=8.5, color=RED,
            fontweight="bold", rotation=27)
    a4.annotate("reported SOG 2 kn (drifting)", xy=(24, 31),
                xytext=(12, 44), fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.9))
    a4.annotate("implied speed 28 kn  ->  position spoofing?",
                xy=(80, 52), xytext=(48, 18), fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.9))
    a4.text(10, 13.5, "MV GREY HERON  ·  general cargo  ·  MMSI 273359xxx",
            fontsize=8, color=MUTED)

    # ---------------- figure titles ----------------
    fig.suptitle("Dark Fleet Radar  -  the ships and the cases we detect",
                 fontsize=14, fontweight="bold", color=NAVY, x=0.012,
                 ha="left", y=0.985)
    fig.text(0.012, 0.945,
             "AIS tracks as our pipeline sees them  ·  ping dots = received "
             "position reports  ·  synthetic illustration",
             fontsize=8.5, color=MUTED)
    fig.text(0.012, 0.012,
             "alerts carry a severity score -> feed the MLlib suspicion model "
             "(bi-class SVM / logistic regression) -> MongoDB vessel dossier",
             fontsize=8, color=TEAL)

    fig.tight_layout(rect=(0, 0.02, 1, 0.94), h_pad=2.2, w_pad=2.4)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join("docs", "assets", f"cases-diagram.{ext}"),
                    bbox_inches="tight", facecolor="white")
    print("wrote docs/assets/cases-diagram.png + .pdf")


if __name__ == "__main__":
    main()
