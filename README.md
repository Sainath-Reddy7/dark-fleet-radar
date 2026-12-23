# Dark Fleet Radar 🛰️

**Global Maritime Intelligence & Dark-Ship Detection** — course project for
**Big Data Analytics (22AIE312)**, Sem 6.

Vessels engaged in sanctions evasion, smuggling, and illegal fishing sometimes
switch off their AIS transponders — "going dark". Dark Fleet Radar is a
pipeline that ingests public AIS archives, rebuilds each ship's track, and
flags behaviour worth an analyst's attention: long silences, holding position
in open water, position jumps that a ship's own speed cannot explain.

> Status (23 Dec 2026): the cleaning stage and the three detectors run on real
> data — one full day (19.9 M rows in 59 s) and eight days (187 M rows in 11
> minutes) — on a laptop with Spark in local mode. The dark-gap list is not yet
> selective: a quarter of all commercial ships show a silence of six hours or
> more in eight days, mostly because of uneven receiver coverage. HDFS, the Java
> MapReduce job, streaming, GraphX, MLlib and MongoDB are written and compile but
> have not been run on real data yet. Measured numbers and what they mean:
> [docs/RESULTS.md](docs/RESULTS.md).

## Architecture (Lambda-style)

```
 BATCH:  DMA AIS files -> HDFS -> MapReduce clean (Java MR) -> Spark RDD detectors
         -> DataFrames/Spark SQL (tracks, port calls) -> MLlib (SVM vs LR)
         -> GraphX (PageRank on trade network)              [Units 1-3, graph U4]
 SPEED:  replay server (socket) -> Spark Streaming (stateful gap watch)
         -> live DARK SHIP alerts                           [Unit 4]
 SERVE:  MongoDB (dossiers, alerts, 2dsphere geo queries)   [Unit 4]
```

Full diagram & stage notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
Syllabus mapping: [SYLLABUS_COVERAGE_MAP.md](SYLLABUS_COVERAGE_MAP.md)

## Dataset

| Fact | Value |
|---|---|
| Source | Danish Maritime Authority historical AIS — public S3 bucket `aisdata.ais.dk` |
| URL pattern | `https://s3.eu-central-1.amazonaws.com/aisdata.ais.dk/2025/aisdk-2025-01-15.zip` |
| What is there | daily files for 1 Jan to 26 Feb 2025 (as checked in December 2026); monthly files before March 2024, back to 2006. Run `python scripts/download_ais.py --list 2025` before choosing dates |
| Size | 15 Jan 2025: 0.63 GB zipped, 3.63 GB as CSV, 19.9 M rows. The 16 to 22 Jan files are 2.8 to 6.6 GB of CSV each; all eight days together are 186,952,731 rows |
| Format | 26-column CSV. The 2025 files are comma-delimited with dot decimals; older files use the Danish locale (semicolons, decimal commas). Timestamps are `dd/MM/yyyy HH:mm:ss` |
| Gotchas | latitude 91 means "no position fix" (0.49 % of rows); about 48 % of rows repeat a position the same station already reported in the same second; the file also contains base stations and buoys, not only ships |
| Licence / ethics | Free public vessel telemetry (AIS is mandated by SOLAS V/19). Not personal data. Cite the DMA. No raw data is committed to this repo |

Measured on 15 Jan 2025: 19,914,968 rows, 3,564 ships. See `docs/RESULTS.md`.

## Repo layout

```
scripts/          download_ais.py, make_sample.py, put_to_hdfs.sh, replay_server.py
                  first_look.py, day_profile.py, summarize_alerts.py   (measuring the data)
src/main/java/    dk.darkfleet.mr      classic Hadoop MapReduce (Unit 1)
src/main/scala/   dk.darkfleet         Spark pipeline (Units 2-4)
  App.scala                            batch driver: cleaning stage, then detectors
  Ais.scala                            AIS CSV parser and the canonical row format
  ingestion/MrTemplateClean.scala      MapReduce template as RDD transformations
  core/                                Detector hierarchy, the three detectors, ConsList, Tracks
  analytics/VoyageSQL.scala            window functions, port calls, star schema
  ml/SuspicionModel.scala              MLlib: LogisticRegression vs LinearSVC
  graph/TradeGraph.scala               GraphX PageRank / components / subgraph
  streaming/DarkShipAlert.scala        stateful DStream dark-ship alarm
  serving/MongoDossier.scala           MongoDB write + geo queries
src/main/resources/ports.csv           Baltic port geofences + choke points (15 ports)
src/main/resources/log4j2.properties   Spark logs at WARN
data/                                  gitignored - raw, extracted and sample data
docs/                                  architecture, results, figures, the team's proposal
tools/                                 generators for the figures and the review deck
```

## Quickstart

### 0. Prerequisites
- Java 17 or 21 (tested on 21) and sbt 1.9+, Python 3.9+ (standard library only)
- Windows only: Hadoop's `winutils.exe` and `hadoop.dll` for Hadoop 3.3.6 in
  `tools/vendor/hadoop/bin` (`build.sbt` puts that folder on `java.library.path`)
- For the full stack: the course Docker cluster (HDFS + YARN + Spark), MongoDB

### 1. Download a day
```bash
python scripts/download_ais.py --mode sample --date 2025-01-15
python scripts/make_sample.py --zip data/raw/aisdk-2025-01-15.zip --rows 200000
```

### 2. Look at the data (one core, about two minutes each)
```bash
python scripts/first_look.py  --zip data/raw/aisdk-2025-01-15.zip   # row count and timing baseline
python scripts/day_profile.py --zip data/raw/aisdk-2025-01-15.zip   # station types, skew, repeats
```

### 3. Run the pipeline
```bash
# on the 200k-row dev sample: a 16-minute slice, so expect 0 alerts
sbt "runMain dk.darkfleet.App data/sample/ais_sample.csv out"

# on a full day (Spark cannot read inside a zip, so extract first)
mkdir -p data/days && unzip -o -j data/raw/aisdk-2025-01-15.zip -d data/days
sbt "runMain dk.darkfleet.App data/days/aisdk-2025-01-15.csv out/day-2025-01-15"

# several days at once: comma-separated input, and more heap
export DFR_HEAP=6g    # default is 4g; eight days need the headroom on a 16 GB laptop
sbt "runMain dk.darkfleet.App data/days/aisdk-2025-01-15.csv,data/days/aisdk-2025-01-16.csv out/two-days"

# read the alerts the way an analyst would
python scripts/summarize_alerts.py out/day-2025-01-15/alerts.csv
```

The output folder holds `clean/` (the canonical table: `mmsi,ts,lat,lon,sog,nav_status,mobile_type`)
and `alerts.csv`. Hadoop refuses to overwrite, so delete the output folder before rerunning.

### 4. In the course Docker cluster (not yet run — see `docs/RESULTS.md`)
```bash
bash scripts/put_to_hdfs.sh          # extracted CSVs -> /darkfleet/raw, then paths, sizes, block report
hadoop jar <jar> dk.darkfleet.mr.AisCleanJob /darkfleet/raw /darkfleet/clean
spark-submit --master <cluster master> --class dk.darkfleet.App <jar> /darkfleet/raw /darkfleet/out/run-1
```

### 5. Streaming demo
```bash
# terminal 1
python scripts/replay_server.py --csv data/sample/ais_sample.csv --speedup 120
# terminal 2
sbt "runMain dk.darkfleet.streaming.DarkShipAlert localhost 9999 10"
```

## Course requirements checklist

- [ ] **HDFS storage.** `scripts/put_to_hdfs.sh` is ready; nothing has been loaded into HDFS yet
- [ ] **MapReduce and/or Spark.** Spark: yes, on real data. The Java MapReduce job compiles but has not been run
- [x] A wide transformation, explained: `reduceByKey` and `groupByKey` in `MrTemplateClean`
- [ ] Scale runs with a timing table: one day and eight days measured; core-count scaling (`scripts/scaling_study.sh`) still to run
- [ ] ML: train/test split, baseline, precision/recall/AUC
- [ ] Spark UI screenshot with stage explanation
- [x] README with reproduction steps
- [x] No raw data in Git

## Roadmap (course timeline)

| Milestone | Date | Scope |
|---|---|---|
| Zeroth review | Dec 15–19 | done: `docs/BDA_PROJECTPROPOSAL.docx` |
| Data & pipeline check | Dec 28–Jan 10 | data in HDFS, MapReduce clean, first aggregates |
| Mid-review | Jan 25–30 | architecture, literature, preprocessing, detectors |
| Final demo & report | Mar 1–15 | ML comparison, GraphX, streaming demo, 10–15 page report |

## Team

| Name | Roll no | Responsibility |
|---|---|---|
| B Sainath Reddy | CB.SC.U4AIE24309 | ingestion, HDFS/MapReduce, repo lead |
| S Nikhil | CB.SC.U4AIE24351 | Spark SQL + MLlib |
| Adithya U K | CB.SC.U4AIE24302 | streaming + MongoDB |
| Indraneel R | CB.SC.U4AIE24323 | GraphX + benchmarks + report |

## Citations

- Danish Maritime Authority, historical AIS data (aisdata.ais.dk), accessed December 2026.
- Apache Spark, Hadoop and MongoDB documentation.
- Literature on dark vessels and AIS gaps: see the reference list in `docs/BDA_PROJECTPROPOSAL.docx`.
