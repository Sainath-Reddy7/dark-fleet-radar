#!/usr/bin/env python3
"""
Dark Fleet Radar - AIS data downloader.

Downloads free historical AIS data from the Danish Maritime Authority (DMA)
public S3 bucket (aisdata.ais.dk, eu-central-1).

Verified facts (2026-12-08):
  - Daily zips since 2024-03:  YYYY/aisdk-YYYY-MM-DD.zip   (~0.5-0.8 GB each)
  - Monthly zips before that:  YYYY/aisdk-YYYY-MM.zip     (~16-18 GB each)
  - One day ~ 20M+ vessel position reports (26-column CSV, Danish locale:
    semicolon or comma delimiter, decimal COMMAS, dd/MM/yyyy HH:mm:ss)

Usage:
  python download_ais.py --list 2025                      # list available files
  python download_ais.py --mode sample --date 2025-06-15  # one day (~0.6 GB)
  python download_ais.py --mode week   --date 2025-06-15  # 7 days
  python download_ais.py --mode month  --date 2024-01     # one monthly zip (~17 GB)
"""
import argparse
import os
import re
import sys
import urllib.error
import urllib.request

BUCKET = "https://s3.eu-central-1.amazonaws.com/aisdata.ais.dk"


def list_keys(prefix: str):
    """Query the S3 bucket listing API for keys under a prefix (e.g. '2025/')."""
    url = f"{BUCKET}/?list-type=2&prefix={prefix}&max-keys=1000"
    with urllib.request.urlopen(url, timeout=60) as r:
        xml_text = r.read().decode("utf-8")
    keys = re.findall(r"<Key>(.*?)</Key>", xml_text)
    sizes = [int(s) for s in re.findall(r"<Size>(\d+)</Size>", xml_text)]
    return list(zip(keys, sizes))


def url_for(date: str) -> str:
    """Build the S3 object URL for a daily (2025-06-15) or monthly (2024-01) date."""
    if "-" in date and len(date.split("-")) == 3:
        y, m, d = date.split("-")
        return f"{BUCKET}/{y}/aisdk-{y}-{m}-{d}.zip"
    y, m = date.split("-")
    return f"{BUCKET}/{y}/aisdk-{y}-{m}.zip"


def dates_for(mode: str, date: str):
    if mode == "month":
        return [date[:7]]
    if mode == "week":
        from datetime import date as d, timedelta
        start = d.fromisoformat(date)
        return [(start + timedelta(days=i)).isoformat() for i in range(7)]
    return [date]


def download(url: str, dest_dir: str):
    """Streaming download with resume support."""
    name = url.rsplit("/", 1)[-1]
    out = os.path.join(dest_dir, name)
    part = out + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": "dark-fleet-radar/0.1 (course project)"})
    with urllib.request.urlopen(req, timeout=120) as r, open(part, "ab") as f:
        total = int(r.headers.get("Content-Length", 0))
        done = os.path.getsize(part)
        if done and total and done >= total:
            print(f"  already complete: {name}")
        else:
            if done:
                req2 = urllib.request.Request(url, headers={
                    "User-Agent": "dark-fleet-radar/0.1",
                    "Range": f"bytes={done}-"})
                r = urllib.request.urlopen(req2, timeout=120)
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total:
                    print(f"\r  {name}: {done/1e9:.2f}/{total/1e9:.2f} GB", end="", flush=True)
            print()
    os.replace(part, out)
    print(f"  saved -> {out}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["sample", "day", "week", "month"], default="sample")
    ap.add_argument("--date", required=True, help="YYYY-MM-DD (day/sample/week) or YYYY-MM (month)")
    ap.add_argument("--dest", default="data/raw", help="destination directory (default data/raw)")
    ap.add_argument("--list", metavar="PREFIX", help="just list bucket contents for a year, e.g. 2025")
    args = ap.parse_args()

    if args.list:
        for k, s in list_keys(args.list + "/"):
            print(f"{k}  ({s/1e9:.2f} GB)")
        return

    os.makedirs(args.dest, exist_ok=True)
    for d in dates_for(args.mode, args.date):
        url = url_for(d)
        print(f"downloading {url}")
        try:
            download(url, args.dest)
        except urllib.error.HTTPError as e:
            print(f"  HTTP {e.code} - file may not exist for {d}; run --list {d[:4]} to see available files", file=sys.stderr)

    print("\nNext steps:")
    print("  python scripts/make_sample.py            # extract a small dev sample")
    print("  bash scripts/put_to_hdfs.sh              # load into HDFS for the pipeline")


if __name__ == "__main__":
    main()
