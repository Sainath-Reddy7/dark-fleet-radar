#!/usr/bin/env python3
"""
Dark Fleet Radar - profile one real AIS day.

One streaming pass over a DMA daily zip; standard library only. Produces the
numbers the report quotes, so that each claim is measured rather than assumed:

  - rows and unique MMSIs per "Type of mobile" (ships vs base stations vs AtoN ...)
  - which MMSIs dominate the traffic, and what kind of station they are
  - message-rate skew among Class A ships only
  - why some rows carry no usable position
  - what same-second repeats contain (same position, or different?), on an
    MMSI sample so the pass fits in memory
  - the "Navigational status" spellings the dataset actually uses

Usage:
  python scripts/day_profile.py --zip data/raw/aisdk-2025-01-15.zip
"""
import argparse
import io
import json
import math
import time
import zipfile
from collections import Counter

EARTH_R_M = 6371008.8


def dist_m(lat1, lon1, lat2, lon2):
    """Great-circle distance in metres."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R_M * math.asin(min(1.0, math.sqrt(a)))


def to_float(s):
    try:
        return float(s)
    except ValueError:
        return None


def skew(per_mmsi, mmsi_type, prefix):
    counts = sorted(c for m, c in per_mmsi.items()
                    if mmsi_type[m].startswith(prefix))
    if not counts:
        return None
    k = max(1, len(counts) // 10)
    return {
        "stations": len(counts),
        "max_msgs": counts[-1],
        "p99_msgs": counts[max(0, int(0.99 * len(counts)) - 1)],
        "median_msgs": counts[len(counts) // 2],
        "top10pct_share_of_rows": round(100.0 * sum(counts[-k:]) / sum(counts), 1),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    ap.add_argument("--sample-mod", type=int, default=20,
                    help="repeat analysis keeps MMSIs with int(MMSI) %% N == 0")
    ap.add_argument("--out", default="data/day_profile.json")
    args = ap.parse_args()

    t0 = time.time()
    rows_by_type = Counter()
    per_mmsi = Counter()
    mmsi_type = {}
    nav_status = Counter()
    rejected = Counter()
    first_ts = last_ts = None
    usable_rows = 0

    multiplicity = Counter()        # rows sharing one (mmsi, timestamp)
    pos_identical = pos_differ = sog_differ = 0
    max_dup_dist_m = 0.0
    first_row = {}

    with zipfile.ZipFile(args.zip) as zf:
        csvs = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        with zf.open(csvs[0]) as raw:
            text = io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace")
            text.readline()
            for line in text:
                # fields used here all come before "Name" (column 12), so a
                # comma inside a quoted name cannot shift them
                f = line.rstrip("\r\n").split(",")
                if len(f) < 9:
                    rejected["fewer than 9 fields"] += 1
                    continue
                ts, mtype, mmsi = f[0], f[1].strip(), f[2].strip()
                rows_by_type[mtype] += 1
                mmsi_type[mmsi] = mtype
                per_mmsi[mmsi] += 1
                nav_status[f[5].strip()] += 1
                if first_ts is None:
                    first_ts = ts
                last_ts = ts

                lat, lon = to_float(f[3]), to_float(f[4])
                if lat is None or lon is None:
                    rejected["position empty or not a number"] += 1
                    continue
                if lat == 91.0:
                    rejected["no position fix (AIS default: latitude 91)"] += 1
                    continue
                if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    rejected["position out of range"] += 1
                    continue
                if not mmsi.isdigit():
                    rejected["MMSI not numeric"] += 1
                    continue
                usable_rows += 1

                if int(mmsi) % args.sample_mod != 0:
                    continue
                key = (mmsi, ts)
                if key not in first_row:
                    first_row[key] = (lat, lon, to_float(f[7]))
                    multiplicity[key] = 1
                    continue
                multiplicity[key] += 1
                sog = to_float(f[7])
                rlat, rlon, rsog = first_row[key]
                d = dist_m(rlat, rlon, lat, lon)
                max_dup_dist_m = max(max_dup_dist_m, d)
                if d < 0.5:
                    pos_identical += 1
                else:
                    pos_differ += 1
                if sog is not None and rsog is not None and abs(sog - rsog) > 0.05:
                    sog_differ += 1

    total = sum(rows_by_type.values())
    types = Counter(mmsi_type.values())
    extra = sum(c - 1 for c in multiplicity.values())
    sampled_rows = sum(multiplicity.values())

    report = {
        "file": args.zip,
        "pass_seconds": round(time.time() - t0, 1),
        "first_timestamp": first_ts,
        "last_timestamp": last_ts,
        "rows_total": total,
        "rows_with_usable_position": usable_rows,
        "rejected_rows": dict(rejected.most_common()),
        "unique_mmsi": len(mmsi_type),
        "rows_by_type": dict(rows_by_type.most_common()),
        "unique_mmsi_by_type": dict(types.most_common()),
        "top12_mmsi": [[m, c, mmsi_type[m]] for m, c in per_mmsi.most_common(12)],
        "skew_class_a": skew(per_mmsi, mmsi_type, "Class A"),
        "skew_class_b": skew(per_mmsi, mmsi_type, "Class B"),
        "navigational_status_values": dict(nav_status.most_common()),
        "repeat_sample": {
            "sample_rule": f"int(MMSI) % {args.sample_mod} == 0",
            "rows_sampled": sampled_rows,
            "extra_rows_beyond_first_per_group": extra,
            "extra_pct_of_sampled_rows": round(100.0 * extra / max(sampled_rows, 1), 2),
            "extra_rows_same_position": pos_identical,
            "extra_rows_different_position": pos_differ,
            "extra_rows_different_sog": sog_differ,
            "max_distance_within_group_m": round(max_dup_dist_m, 1),
        },
    }
    print(json.dumps(report, indent=2))
    try:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
        print(f"\nwrote {args.out}")
    except OSError as e:
        print(f"\ncould not write {args.out}: {e}")


if __name__ == "__main__":
    main()
