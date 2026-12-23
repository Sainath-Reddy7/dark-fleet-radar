#!/usr/bin/env bash
# Dark Fleet Radar - load extracted AIS CSVs into HDFS (course requirement:
# data is stored in HDFS). Run where `hdfs` is on PATH (the course Docker cluster).
#
# Spark cannot read inside .zip, so this uploads the extracted CSVs, not the
# archives. Extract first, e.g.
#   mkdir -p data/days && unzip -o -j data/raw/aisdk-2025-01-15.zip -d data/days
#
# Usage: bash scripts/put_to_hdfs.sh [local_dir]
#   default local_dir = data/days
#
# Prints the HDFS paths, sizes and a block report: the evidence the report
# needs (handout section 6: "Show the HDFS paths and file sizes in your report").
#
# The pipeline then reads HDFS paths like any other:
#   spark-submit --master <cluster master> --class dk.darkfleet.App <jar> \
#       /darkfleet/raw /darkfleet/out/run-1

set -euo pipefail

LOCAL_DIR="${1:-data/days}"
HDFS_BASE="/darkfleet"

shopt -s nullglob
files=("$LOCAL_DIR"/*.csv)
if [ ${#files[@]} -eq 0 ]; then
  echo "no CSV files in $LOCAL_DIR - extract the daily archives first (see header)" >&2
  exit 1
fi

hdfs dfs -mkdir -p "$HDFS_BASE/raw" "$HDFS_BASE/sample" "$HDFS_BASE/out"

echo "== raw CSVs -> $HDFS_BASE/raw =="
hdfs dfs -put -f "${files[@]}" "$HDFS_BASE/raw/"

if [ -f data/sample/ais_sample.csv ]; then
  echo "== dev sample -> $HDFS_BASE/sample =="
  hdfs dfs -put -f data/sample/ais_sample.csv "$HDFS_BASE/sample/"
fi

echo
echo "== HDFS paths and sizes (report evidence) =="
hdfs dfs -du -h "$HDFS_BASE"
echo
echo "== block report (report evidence) =="
hdfs fsck "$HDFS_BASE/raw" -files -blocks | grep -E "^/" | head -20
