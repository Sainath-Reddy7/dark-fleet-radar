#!/usr/bin/env bash
# Dark Fleet Radar - load AIS data into HDFS (course requirement: data stored in HDFS).
# Run inside the course Docker cluster (or anywhere hdfs is on PATH).
#
# Usage: bash scripts/put_to_hdfs.sh [local_dir]
#   default local_dir = data/raw
#
# The final `hdfs dfs -ls` output (paths + sizes) is report evidence for
# handout section 6 ("Show the HDFS paths and file sizes in your report").

set -euo pipefail

LOCAL_DIR="${1:-data/raw}"
HDFS_BASE="/darkfleet"

hdfs dfs -mkdir -p "$HDFS_BASE/raw" "$HDFS_BASE/sample" "$HDFS_BASE/clean"

echo "== raw daily/monthly zips =="
hdfs dfs -put -f "$LOCAL_DIR"/*.zip "$HDFS_BASE/raw/" 2>/dev/null || echo "(no zips found in $LOCAL_DIR)"

# sample CSV for development (created by scripts/make_sample.py)
if [ -f data/sample/ais_sample.csv ]; then
  echo "== dev sample =="
  hdfs dfs -put -f data/sample/ais_sample.csv "$HDFS_BASE/sample/"
fi

echo "== HDFS contents (screenshot this for the report) =="
hdfs dfs -ls -h -R "$HDFS_BASE"

echo
echo "HDFS block report evidence:"
hdfs fsck "$HDFS_BASE" -files -blocks -locations | head -40
