# Milestone 1 Results — Data & Pipeline Check (Dec 2026)

Real numbers from the first full contact between our pipeline and the real dataset.
All measurements: `aisdk-2025-01-15.zip` (one day, Danish straits AIS), this laptop.

## The dataset, measured (not estimated)

| Metric | Value | Note |
|---|---|---|
| Rows in one day | **19,914,968** | our ~20 M estimate was accurate |
| Malformed rows | 98,124 (**0.49 %**) | real dirty data - the cleaning stage has a genuine job |
| Unique vessels | **3,888** | in a single day, in one small sea |
| Same-second duplicate reports | **9,581,653 (48.1 %!)** | overlapping base stations - the combiner story, proven |
| Busiest vessel | MMSI 2579999: **130,308 msgs/day** | vs median **981** = **133x skew** |
| Single-node pass (Python, streaming) | 161 s = **123,764 rows/s** | the baseline Spark has to beat |

Source: `scripts/first_look.py`, report saved to `data/first_look_report.json`.

## What these numbers prove (viva ammunition)

1. **Volume is real.** 19.9 M rows/day -> a week is ~140 M, a month ~600 M. The
   handout's "fits in laptop memory" pitfall does not apply to us.
2. **Veracity is real.** 0.49 % malformed + 48 % duplicates + "Unknown" fields.
   Cleaning is not cosmetic: dedup alone halves the dataset.
3. **Skew is real and extreme.** One vessel emits 133x the median message rate
   (ferries/base-station artifacts). This is precisely why our MapReduce job
   has a combiner and a custom MMSI partitioner - without them, one reducer
   drowns.
4. **The baseline exists.** 123 k rows/s single-threaded Python. Spark's
   parallel + lazy-evaluated job gets benchmarked against this number for the
   scale study (day -> week -> month).

## Format verification on real rows (assumption -> reality)

| Assumption in our parsers | Reality (2025 files) | Handling |
|---|---|---|
| `;` or `,` delimiter | comma | auto-detection (both parsers) |
| decimal commas | dot decimals in 2025; commas in older archives | `replace(',', '.')` covers both |
| dd/MM/yyyy HH:mm:ss | confirmed (`15/01/2025 00:00:00`) | explicit format parsing |
| header line | `# Timestamp,...` 26 columns, matches DMA README | column-index parsing ignores header quirks |
| unknown/empty fields | `Unknown`, empty ROT/draught | None-safe parsing everywhere |

## Pipeline status

- Project **compiles cleanly** (Spark 3.5.1 / Scala 2.12 on Java 21; fixed
  imports, `col()` usage, DStream `.transform(_.distinct())`, Mongo connector
  10.x API, Java-21 `--add-opens`, Windows winutils).
- **End-to-end run on real data: SUCCESS** (`sbt "runMain dk.darkfleet.App
  data/sample/ais_sample.csv out"`, 18 s on the dev sample):
  - 200,000 raw rows -> **104,972 clean pings** (47.5 % dropped by same-second
    dedup - independently matching the 48.1 % duplicate rate measured by
    first_look.py: two code paths agreeing on real data)
  - **357 alerts fired and saved** (`out/alerts.csv`), all SPEED_ANOMALY on
    this slice - top hit: implied 169 kn vs reported 14.4 kn
  - zero DARK_GAP / LOITERING in this slice, as expected: the sample spans
    ~90 seconds of one day, and those detectors need hours of track
- **Detector refinement insight for the report:** many first-pass speed
  anomalies are base-station handoff artifacts (the same ping heard by two
  receivers lands with slightly different timestamps/positions). Planned
  fix: dedup on (mmsi, ts) across receivers *before* speed computation -
  already how the MapReduce combiner path works; the RDD path will match it.
- Within-day dark-gap detection is limited by design: a vessel going dark at
  23:00 reappears the next day -> **multi-day (week) download is the next
  step**, after which DarkGapDetector runs across day boundaries.

## Next steps (rest of the milestone window)

1. Download the week (7 daily zips, ~4 GB) -> cross-day gap detection.
2. Load into HDFS on the course Docker cluster (`scripts/put_to_hdfs.sh`)
   + capture fsck evidence.
3. Run classic Java MapReduce `AisCleanJob` on the cluster vs the Spark RDD
   version - first MR-vs-Spark timing row for the report.
4. First aggregate outputs: dark-gap candidates over the week, top vessels by
   dark hours.
