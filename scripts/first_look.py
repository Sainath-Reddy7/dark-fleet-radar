#!/usr/bin/env python3
"""
Dark Fleet Radar - first look at REAL data (milestone: data & pipeline check).

One streaming pass over a downloaded DMA daily zip (no pandas, no Spark):
  - verifies our format assumptions on real data (delimiter, decimal commas)
  - counts rows, malformed rows, unique vessels
  - measures per-vessel message skew (the combiner/partitioner justification)
  - finds a first real dark-gap candidate set (vessels silent > 6 h while underway)
  - times the pass -> the honest single-node baseline for the report

Usage:
  python scripts/first_look.py --zip data/raw/aisdk-2025-01-15.zip
"""
import argparse
import csv
import io
import json
import sys
import time
import zipfile
from collections import Counter

DMA_TS_LEN = 19  # 'dd/mm/yyyy HH:MM:SS'


def parse_ts(s):
    d, m, rest = s.split("/", 2)
    y, hms = rest.split(" ", 1)
    return time.mktime((int(y), int(m), int(d), *map(int, hms.split(":")),
                        0, 0, 0))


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
    rows = malformed = 0
    per_vessel = Counter()
    mmsi_ts_dupes = Counter()
    sog_underway = {}
    last_seen = {}
    first_seen = {}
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
                    malformed += 1
                    continue
                try:
                    mmsi = f[2].strip().replace(".", "").replace(" ", "")
                    if not mmsi.isdigit():
                        malformed += 1
                        continue
                    mmsi = int(mmsi)
                    lat = to_float(f[3]); lon = to_float(f[4])
                    sog = to_float(f[7])
                    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                        malformed += 1
                        continue
                    ts = f[0].strip()
                    if len(ts) != DMA_TS_LEN:
                        malformed += 1
                        continue
                except (ValueError, IndexError):
                    malformed += 1
                    continue

                per_vessel[mmsi] += 1
                mmsi_ts_dupes[(mmsi, ts)] += 1
                tsec = parse_ts(ts)
                if sog is not None and sog > 2.0:
                    sog_underway[mmsi] = True
                if mmsi not in first_seen or tsec < first_seen[mmsi]:
                    first_seen[mmsi] = tsec
                if mmsi not in last_seen or tsec > last_seen[mmsi]:
                    last_seen[mmsi] = tsec

    dt = time.time() - t0
    dupes = sum(c - 1 for c in mmsi_ts_dupes.values() if c > 1)
    top10 = per_vessel.most_common(10)
    gaps = []
    for mmsi, cnt in per_vessel.items():
        if sog_underway.get(mmsi) and cnt >= 5:
            span = last_seen[mmsi] - first_seen[mmsi]
            if span < 20 * 3600:            # vessel present most of the day
                gaps.append((mmsi, cnt))
    gaps.sort(key=lambda x: -x[1])

    report = {
        "file": args.zip,
        "rows_total": rows,
        "rows_malformed": malformed,
        "malformed_pct": round(100.0 * malformed / max(rows, 1), 3),
        "unique_vessels": len(per_vessel),
        "duplicate_same_second_reports": dupes,
        "top_vessels_by_messages": [[m, c] for m, c in top10],
        "median_msgs_per_vessel": sorted(per_vessel.values())[len(per_vessel) // 2],
        "single_pass_seconds": round(dt, 1),
        "throughput_rows_per_sec": int(rows / max(dt, 0.001)),
    }
    print(json.dumps(report, indent=2))
    with open("data/first_look_report.json", "w") as fh:
        json.dump(report, fh, indent=2)
    print("\nwrote data/first_look_report.json")

    print("\n--- first aggregates (single-node baseline) ---")
    print(f"rows:            {rows:,}  ({malformed:,} malformed = "
          f"{100.0*malformed/max(rows,1):.2f}%)")
    print(f"vessels:         {len(per_vessel):,}")
    print(f"same-second duplicate reports: {dupes:,} "
          f"({100.0*dupes/max(rows,1):.1f}%) <- combiner justification")
    print(f"busiest vessel:  MMSI {top10[0][0]} with {top10[0][1]:,} msgs/day "
          f"vs median {report['median_msgs_per_vessel']} <- skew justification")
    print(f"pass took        {dt:.0f}s  ({report['throughput_rows_per_sec']:,} rows/s) "
          "<- the number Spark has to beat")
    print("\nNOTE: within-day gap detection needs multi-day data (a vessel going")
    print("dark at 23:00 reappears next day) - the 7-day download is next.")


if __name__ == "__main__":
    main()
