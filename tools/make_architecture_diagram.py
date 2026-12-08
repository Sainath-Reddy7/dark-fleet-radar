#!/usr/bin/env python3
"""
Dark Fleet Radar - system architecture diagram (clean IEEE/block style).

Lambda architecture: batch layer (historical truth) + speed layer (live
dark-ship alarms) + serving layer (MongoDB). Every box carries its syllabus
unit badge. Matches the deck + docs/ARCHITECTURE.md.

Outputs: docs/assets/architecture.png and .pdf
Run from repo root:  python tools/make_architecture_diagram.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

NAVY, TEAL, BLUE, GREEN = "#0B2545", "#16697A", "#3A7CA5", "#5B8C5A"
RED = "#D62828"
TINT = {"navy": "#DCE6EE", "teal": "#E3EFF0", "blue": "#E4EDF3",
        "green": "#E6EFE6", "red": "#F9E3E3", "gray": "#F2F4F5"}
INK, MUTED, EDGE = "#2B2D42", "#5C6B73", "#C6CFD4"

FIG_W, FIG_H = 12.4, 5.3
CX, CY = 122.0, 52.0  # data-coordinate canvas


def box(ax, x, y, w, h, title, sub=None, fill=TINT["gray"],
        edge=EDGE, tcol=INK, unit=None, unit_col=NAVY, title_fs=10.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                boxstyle="round,pad=0.4,rounding_size=1.1",
                fc=fill, ec=edge, lw=1.1, zorder=3))
    if sub:
        ax.text(x + w / 2, y + h * 0.62, title, ha="center", va="center",
                fontsize=title_fs, fontweight="bold", color=tcol, zorder=4)
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center",
                fontsize=7.6, color=MUTED, zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=title_fs, fontweight="bold", color=tcol, zorder=4)
    if unit:
        ub_w = 4.4
        ax.add_patch(Rectangle((x + w - ub_w - 0.8, y + h - 3.0), ub_w, 2.5,
                     fc=unit_col, ec="none", zorder=5))
        ax.text(x + w - ub_w / 2 - 0.8, y + h - 1.75, unit, ha="center",
                va="center", fontsize=7.5, fontweight="bold", color="white",
                zorder=6)


def arrow(ax, x1, y1, x2, y2, color="#8A97A0", lw=1.6, elbow=None):
    """elbow=(angleA, angleB) uses an orthogonal connection."""
    cs = "arc3,rad=0" if elbow is None else f"angle,angleA={elbow[0]},angleB={elbow[1]},rad=0"
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), zorder=2,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                mutation_scale=13, connectionstyle=cs,
                                shrinkA=1, shrinkB=1))


def poly_arrow(ax, pts, color="#8A97A0", lw=1.6):
    """Orthogonal polyline connector with an arrowhead on the final segment."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, zorder=2,
            solid_capstyle="round")
    ax.annotate("", xy=pts[-1], xytext=pts[-2], zorder=2,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                mutation_scale=13, shrinkA=0, shrinkB=0))


def main():
    fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=200)
    ax.set_xlim(0, CX); ax.set_ylim(0, CY)
    ax.axis("off")

    # ---- lane labels ----
    ax.text(1, 48.6, "BATCH LAYER", fontsize=9, fontweight="bold",
            color=MUTED)
    ax.text(24, 47.4, "historical truth - recomputable", fontsize=7.5,
            color=MUTED, style="italic")
    ax.text(1, 33.0, "SPEED LAYER", fontsize=9, fontweight="bold", color=RED)
    ax.text(14.5, 33.0, "live alarms - latency first", fontsize=7.5,
            color=RED, style="italic")
    ax.text(1, 13.6, "SERVING LAYER", fontsize=9, fontweight="bold",
            color=MUTED)

    # ---- batch row ----
    by, bh = 35.5, 10.5
    box(ax, 1,  by, 15, bh, "DMA AIS zips", "S3 · daily · 0.5-0.8 GB", TINT["navy"])
    box(ax, 21, by, 15, bh, "HDFS", "/darkfleet/raw", TINT["gray"], unit="U1", unit_col=NAVY)
    box(ax, 41, by, 21, bh, "MapReduce clean", "combiner · partitioner ·\nsecondary sort", TINT["teal"], unit="U1", unit_col=NAVY)
    box(ax, 67, by, 19, bh, "RDD detectors", "gap · loitering · speed", TINT["teal"], unit="U2", unit_col=TEAL)
    box(ax, 91, by, 22, bh, "Spark SQL + MLlib", "lead/lag windows ·\nSVM vs logistic reg.", TINT["blue"], unit="U3", unit_col=BLUE)
    arrow(ax, 16, by + bh / 2, 21, by + bh / 2)
    arrow(ax, 36, by + bh / 2, 41, by + bh / 2)
    arrow(ax, 62, by + bh / 2, 67, by + bh / 2)
    arrow(ax, 86, by + bh / 2, 91, by + bh / 2)

    # GraphX (batch, fed by SQL port calls)
    box(ax, 91, 20.5, 22, 10, "GraphX", "trade graph · PageRank ·\nconnected components", TINT["green"], unit="U4", unit_col=GREEN)
    arrow(ax, 102, by, 102, 30.5)

    # ---- speed row ----
    sy, sh = 34.0, 10.0
    box(ax, 1,  20.5, 16, sh, "replay server", "socket · real day ·\nspeedup xN", TINT["gray"])
    box(ax, 24, 20.5, 19, sh, "Spark Streaming", "stateful · checkpoint", TINT["green"], unit="U4", unit_col=GREEN)
    box(ax, 50, 20.5, 20, sh, "DARK-SHIP ALERT", "< 30 s from silence", TINT["red"], edge=RED, tcol=RED, unit="U4", unit_col=RED)
    arrow(ax, 17, 20.5 + sh / 2, 24, 20.5 + sh / 2)
    arrow(ax, 43, 20.5 + sh / 2, 50, 20.5 + sh / 2)

    # ---- serve row ----
    vy, vh = 2.0, 10.0
    box(ax, 50, vy, 20, vh, "MongoDB", "dossiers · 2dsphere geo", TINT["gray"], unit="U4", unit_col=GREEN)
    box(ax, 79, vy, 20, vh, "dashboard + report", "alerts · ranked ports", TINT["navy"])
    arrow(ax, 60, 20.5, 60, 12.6, color=RED)
    arrow(ax, 70, vy + vh / 2, 79, vy + vh / 2)
    poly_arrow(ax, [(102, 20.5), (102, 16.6), (89, 16.6), (89, 12.6)],
               color=GREEN)

    fig.suptitle("Dark Fleet Radar - Lambda architecture over the BDA stack",
                 fontsize=13, fontweight="bold", color=NAVY, x=0.012,
                 ha="left", y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join("docs", "assets", f"architecture.{ext}"),
                    bbox_inches="tight", facecolor="white")
    print("wrote docs/assets/architecture.png + .pdf")


if __name__ == "__main__":
    main()
