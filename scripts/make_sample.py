#!/usr/bin/env python3
"""
Dark Fleet Radar - sample extractor.

Takes the first N rows from a downloaded DMA daily zip (unzipping only the
first CSV inside) and writes a small dev sample. The course handout says:
"Always prototype on a sample" - this is that sample.

Usage:
  python make_sample.py --zip data/raw/aisdk-2025-06-15.zip --rows 200000
  -> writes data/sample/ais_sample.csv  (~200k pings, fits in driver memory)
"""
import argparse
import csv
import io
import os
import sys
import zipfile

DELIMS = (";", ",")


def sniff_delim(header: str) -> str:
    return max(DELIMS, key=header.count)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    ap.add_argument("--rows", type=int, default=200_000)
    ap.add_argument("--out", default=os.path.join("data", "sample", "ais_sample.csv"))
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with zipfile.ZipFile(args.zip) as zf:
        csvs = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csvs:
            sys.exit("no CSV inside zip - unexpected archive layout")
        with zf.open(csvs[0]) as raw, open(args.out, "w", newline="", encoding="utf-8") as out:
            text = io.TextIOWrapper(raw, encoding="utf-8-sig", errors="replace")
            header = text.readline().rstrip("\r\n")
            delim = sniff_delim(header)
            print(f"source CSV: {csvs[0]}  delimiter: {delim!r}")
            out.write(header + "\n")
            writer = csv.writer(out)
            n = 0
            for line in text:
                if not line.strip():
                    continue
                writer.writerow(next(csv.reader([line.rstrip("\r\n")], delimiter=delim)))
                n += 1
                if n >= args.rows:
                    break
    print(f"wrote {n} rows -> {args.out}")


if __name__ == "__main__":
    main()
