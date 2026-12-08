#!/usr/bin/env python3
"""
Dark Fleet Radar - AIS replay server for Spark Streaming (Unit 4).

Reads a clean AIS CSV sample and re-broadcasts it line-by-line over a TCP
socket, simulating a live vessel-position feed. Speed-up factor compresses
hours of traffic into minutes so dark-ship alerts fire during a demo.

Usage:
  python replay_server.py --csv data/sample/ais_sample.csv --port 9999 --speedup 60

Spark side (see src/main/scala/dk/darkfleet/streaming/DarkShipAlert.scala):
  ssc.socketTextStream("localhost", 9999)
"""
import argparse
import csv
import socket
import time
from datetime import datetime

DELIMS = (";", ",")


def parse_ts(s: str):
    for fmt in ("%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except ValueError:
            continue
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--port", type=int, default=9999)
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--speedup", type=float, default=60.0,
                    help="time compression (60 = 1 hour of traffic in 1 minute)")
    ap.add_argument("--loop", action="store_true", help="restart from beginning when finished")
    args = ap.parse_args()

    with open(args.csv, newline="", encoding="utf-8-sig") as f:
        header = f.readline().rstrip("\r\n")
        delim = max(DELIMS, key=header.count)
        rows = list(csv.reader(f, delimiter=delim))

    # timestamp is column 0 in DMA CSV files
    rows = [r for r in rows if r and parse_ts(r[0])]
    rows.sort(key=lambda r: parse_ts(r[0]))
    print(f"{len(rows)} pings queued, speedup {args.speedup}x, listening on {args.host}:{args.port}")

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((args.host, args.port))
    srv.listen(1)

    while True:
        conn, addr = srv.accept()
        print("spark connected:", addr)
        try:
            prev_ts = None
            for r in rows:
                ts = parse_ts(r[0])
                if prev_ts is not None:
                    wait = (ts - prev_ts).total_seconds() / args.speedup
                    if 0 < wait < 5:      # cap pauses; long gaps stay short for demos
                        time.sleep(wait)
                conn.sendall((";".join(r) + "\n").encode("utf-8"))
                prev_ts = ts
        except (BrokenPipeError, ConnectionResetError):
            print("spark disconnected, waiting for reconnect")
        finally:
            conn.close()
        if not args.loop:
            break
    srv.close()


if __name__ == "__main__":
    main()
