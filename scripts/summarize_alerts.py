#!/usr/bin/env python3
"""
Dark Fleet Radar - summarise one alerts.csv written by dk.darkfleet.App.

Breaks each detector's alerts down the way an analyst would read them:

  DARK_GAP       by where the ship reappears relative to where it went silent.
                 A ship silent for hours that comes back a few km away, inside
                 covered waters, is a far stronger candidate than one that
                 reappears hundreds of km away - that one probably just sailed
                 out of receiver coverage.
  LOITERING      by duration
  SPEED_ANOMALY  by jump distance

Usage:
  python scripts/summarize_alerts.py out/day-2025-01-15/alerts.csv
"""
import csv
import re
import sys
from collections import Counter

KINDS = ("DARK_GAP", "LOITERING", "SPEED_ANOMALY")


def number(pattern, text):
    m = re.search(pattern, text)
    return float(m.group(1)) if m else None


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    print(f"{len(rows)} alerts in {sys.argv[1]}")
    by_kind = Counter(r["kind"] for r in rows)
    for kind in KINDS:
        ships = {r["mmsi"] for r in rows if r["kind"] == kind}
        print(f"  {kind:<14} {by_kind.get(kind, 0):>6} alerts on {len(ships)} stations")

    gaps = [r for r in rows if r["kind"] == "DARK_GAP"]
    if gaps:
        km = [number(r"(\d+) km apart", r["details"]) for r in gaps]
        hours = sorted(float(r["metric"]) for r in gaps)
        print("\nDARK_GAP: distance from where the ship went silent to where it reappeared")
        for lo, hi, label in ((0, 20, "  0- 20 km"), (20, 50, " 20- 50 km"),
                              (50, 150, " 50-150 km"), (150, 10 ** 9, "150+    km")):
            n = sum(1 for d in km if lo <= d < hi)
            print(f"  {label}: {n:5d}  ({100.0 * n / len(km):.0f} %)")
        print(f"  silence length: median {hours[len(hours) // 2]:.1f} h, longest {hours[-1]:.1f} h")
        per_ship = Counter(r["mmsi"] for r in gaps)
        print(f"  ships with two or more gaps in this run: "
              f"{sum(1 for c in per_ship.values() if c >= 2)}")
        print("  strongest candidates (silent 6 h or more, back within 20 km):")
        strong = sorted((r for r, d in zip(gaps, km) if d is not None and d < 20),
                        key=lambda r: -float(r["metric"]))
        for r in strong[:10]:
            print(f"    mmsi {r['mmsi']:<12} {r['details']}")

    loiter = [r for r in rows if r["kind"] == "LOITERING"]
    if loiter:
        mins = sorted(number(r"(\d+) min", r["details"]) for r in loiter)
        print(f"\nLOITERING: duration median {mins[len(mins) // 2]:.0f} min, "
              f"longest {mins[-1]:.0f} min; "
              f"{sum(1 for m in mins if m >= 360)} of {len(mins)} lasted 6 h or more")
        print("  longest:")
        for r in sorted(loiter, key=lambda r: -float(r["metric"]))[:5]:
            print(f"    mmsi {r['mmsi']:<12} {r['details']}")

    speed = [r for r in rows if r["kind"] == "SPEED_ANOMALY"]
    if speed:
        jumps = sorted(number(r"jumped ([\d.]+) km", r["details"]) for r in speed)
        per_ship = Counter(r["mmsi"] for r in speed)
        print(f"\nSPEED_ANOMALY: {len(speed)} position jumps on {len(per_ship)} stations")
        print("  by jump size (100 km or more in seconds is a faulty GPS feed, not a ship):")
        for lo, hi, label in ((0, 5, "   1-   5 km"), (5, 20, "   5-  20 km"),
                              (20, 100, "  20- 100 km"), (100, 1000, " 100-1000 km"),
                              (1000, 10 ** 9, "1000+      km")):
            n = sum(1 for j in jumps if lo <= j < hi)
            print(f"    {label}: {n:4d} ({100.0 * n / len(jumps):.0f} %)")
        print(f"  stations jumping once: {sum(1 for c in per_ship.values() if c == 1)}; "
              f"twice to four times: {sum(1 for c in per_ship.values() if 2 <= c <= 4)}; "
              f"five times or more: {sum(1 for c in per_ship.values() if c >= 5)}")
        print("  largest under 100 km:")
        under = sorted((r for r in speed if number(r"jumped ([\d.]+) km", r["details"]) < 100),
                       key=lambda r: -number(r"jumped ([\d.]+) km", r["details"]))
        for r in under[:8]:
            print(f"    mmsi {r['mmsi']:<12} {r['details']}")


if __name__ == "__main__":
    main()
