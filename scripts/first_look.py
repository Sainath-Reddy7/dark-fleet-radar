#!/usr/bin/env python3
"""
Dark Fleet Radar - first look at REAL data (milestone: data & pipeline check).

One streaming pass, single core, over a downloaded DMA daily zip (no pandas,
no Spark). Its main job is the timing: this is the single-node baseline the
Spark runs are compared with. It also counts rows, rows without a usable
position, and stations (ships AND shore stations).

For anything about *what kind* of station sends the traffic, and about the
duplicates, use scripts/day_profile.py - it separates ships from base
stations, which this pass does not.

Usage:
  python scripts/first_look.py --zip data/raw/aisdk-2025-01-15.zip
"""
import argparse
import io
import json
import time
import zipfile
from collections import Counter

DMA_TS_LEN = 19  # 'dd/mm/yyyy HH:MM:SS'


def to_float(s):
    if not s:
        return None
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    args = ap.parse_args()

    t0 = time.time()
    rows = without_position = 0
    per_station = Counter()
    mmsi_ts_dupes = Counter()
    header = None
    delim_used = None

    with zipfile.ZipFile(args.zip) as zf:
        csvs = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        print(f"archive contains {len(csvs)} csv file(s): {csvs[:3]}")
        with zf.open(csvs[0]) as raw:
            text = io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace")
            header = text.readline().rstrip("\r\n")
            delim_used = ";" if header.count(";") >= header.count(",") else ","
            n_cols = len(header.split(delim_used))
            print(f"header: {n_cols} columns, delimiter {delim_used!r}")
            print(f"columns: {header[:180]}...")
            for line in text:
                if not line.strip():
                    continue
                rows += 1
                f = line.rstrip("\r\n").split(delim_used)
                if len(f) < 9:
                    without_position += 1
                    continue
                try:
                    mmsi = f[2].strip().replace(".", "").replace(" ", "")
                    if not mmsi.isdigit():
                        without_position += 1
                        continue
                    mmsi = int(mmsi)
                    lat = to_float(f[3]); lon = to_float(f[4])
                    sog = to_float(f[7])
                    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                        without_position += 1
                        continue
                    ts = f[0].strip()
                    if len(ts) != DMA_TS_LEN:
                        without_position += 1
                        continue
                except (ValueError, IndexError):
                    without_position += 1
                    continue

                per_station[mmsi] += 1
                mmsi_ts_dupes[(mmsi, ts)] += 1

    dt = time.time() - t0
    dupes = sum(c - 1 for c in mmsi_ts_dupes.values() if c > 1)
    top10 = per_station.most_common(10)

    report = {
        "file": args.zip,
        "rows_total": rows,
        "rows_without_usable_position": without_position,
        "without_position_pct": round(100.0 * without_position / max(rows, 1), 3),
        "unique_stations": len(per_station),
        "same_second_repeat_rows": dupes,
        "top_stations_by_messages": [[m, c] for m, c in top10],
        "median_msgs_per_station": sorted(per_station.values())[len(per_station) // 2],
        "single_pass_seconds": round(dt, 1),
        "throughput_rows_per_sec": int(rows / max(dt, 0.001)),
    }
    print(json.dumps(report, indent=2))
    with open("data/first_look_report.json", "w") as fh:
        json.dump(report, fh, indent=2)
    print("\nwrote data/first_look_report.json")

    print("\n--- single-node baseline ---")
    print(f"rows:                  {rows:,}")
    print(f"no usable position:    {without_position:,} "
          f"({100.0*without_position/max(rows,1):.2f}%) - AIS sends latitude 91 "
          "when a message has no position fix")
    print(f"stations:              {len(per_station):,} (ships and shore stations; "
          "see day_profile.py for the split)")
    print(f"same-second repeats:   {dupes:,} "
          f"({100.0*dupes/max(rows,1):.1f}%) - what dedup removes")
    print(f"pass took              {dt:.0f}s on one core "
          f"({report['throughput_rows_per_sec']:,} rows/s)")


if __name__ == "__main__":
    main()
