# Dark Fleet Radar 🛰️

**Global Maritime Intelligence & Dark-Ship Detection** — course project for
**Big Data Analytics (22AIE312)**, Sem 6.

Vessels engaged in sanctions evasion, smuggling, and illegal fishing routinely
switch off their AIS transponders — "going dark". Dark Fleet Radar ingests
**hundreds of millions of real vessel position signals**, reconstructs vessel
behavior at scale, flags dark-ship events in real time, and maps the port-to-port
trade network with graph analytics.

> Status: scaffolding + ingestion + detectors implemented; SQL/ML/graph/streaming
> stages wired end-to-end for the sample dataset. See [Roadmap](#roadmap).

---

## Architecture (Lambda-style)

```
 BATCH:  DMA AIS zips -> HDFS -> MapReduce clean (Java MR) -> Spark RDD detectors
         -> DataFrames/Spark SQL (tracks, port calls) -> MLlib (SVM vs LR)
         -> GraphX (PageRank on trade network)              [Units 1-3, graph U4]
 SPEED:  replay server (socket) -> Spark Streaming (stateful gap watch)
         -> live DARK SHIP alerts                           [Unit 4]
 SERVE:  MongoDB (dossiers, alerts, 2dsphere geo queries)   [Unit 4]
```

Full diagram & stage notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
Full syllabus mapping (54/54 topics): [SYLLABUS_COVERAGE_MAP.md](SYLLABUS_COVERAGE_MAP.md)

## Dataset (verified 2026-12-08)

| Fact | Value |
|---|---|
| Source | Danish Maritime Authority historical AIS — public S3 bucket `aisdata.ais.dk` |
| URL pattern | daily since 2024-03: `.../2025/aisdk-2025-06-15.zip`; monthly before: `.../2024/aisdk-2024-01.zip` |
| Size | ~0.5–0.8 GB/day zipped (≈20M+ pings/day); monthly zips 16–18 GB |
| Format | 26-column CSV, Danish locale (`;` or `,` delimiter, **decimal commas**, `dd/MM/yyyy HH:mm:ss`) |
| Licence / ethics | Free public vessel telemetry (mandatory AIS broadcasts under SOLAS V/19). Not personal data. Cite DMA. No raw data is committed to this repo. |

Scale plan (course §6 "show scale"): sample = 1 day (~20M rows) → week (~140M) →
month (~600M+), reporting input size vs runtime for each.

## Repo layout

```
scripts/          download_ais.py, make_sample.py, put_to_hdfs.sh, replay_server.py
src/main/java/    dk.darkfleet.mr      classic Hadoop MapReduce (Unit 1)
src/main/scala/   dk.darkfleet         Spark pipeline (Units 2-4)
  App.scala                            end-to-end batch driver
  Ais.scala                            DMA CSV parser (decimal commas etc.)
  ingestion/MrTemplateClean.scala      MR template as RDD transformations
  core/                                Detector hierarchy + ConsList
  analytics/VoyageSQL.scala            window functions, port calls, star schema
  ml/SuspicionModel.scala              MLlib: LogisticRegression vs LinearSVC
  graph/TradeGraph.scala               GraphX PageRank / components / subgraph
  streaming/DarkShipAlert.scala        stateful DStream dark-ship alarm
  serving/MongoDossier.scala           MongoDB write + geo queries
src/main/resources/ports.csv           Baltic port geofences + choke points
data/                                  gitignored - raw & sample data
docs/                                  architecture + proposal
docs/assets/                           figures: problem map, architecture, detection-cases sheet
```

## Quickstart

### 0. Prerequisites
- Java 8/11, sbt 1.9+, Python 3.9+ (requests not needed; stdlib only)
- For the full stack: the course Docker cluster (HDFS + YARN + Spark), MongoDB

### 1. Download a sample day (~0.6 GB)
```bash
python scripts/download_ais.py --mode sample --date 2025-01-15
python scripts/make_sample.py --zip data/raw/aisdk-2025-01-15.zip --rows 200000
```

### 2. Local end-to-end run (no cluster needed)
```bash
sbt "runMain dk.darkfleet.App data/sample/ais_sample.csv out"
```
You should see clean ping counts, then detector alerts (DARK_GAP / LOITERING /
SPEED_ANOMALY) on the sample.

### 3. Full run in the course Docker cluster
```bash
bash scripts/put_to_hdfs.sh                       # HDFS paths + sizes evidence
hadoop jar <jar> dk.darkfleet.mr.AisCleanJob /darkfleet/raw-x /darkfleet/clean
hadoop jar <jar> dk.darkfleet.mr.AisSearchJob /darkfleet/raw-x /darkfleet/search/<mmsi> <mmsi>
sbt package && spark-submit --class dk.darkfleet.App \
  target/scala-2.12/*.jar /darkfleet/clean /darkfleet/out
```

### 4. Streaming demo
```bash
# terminal 1
python scripts/replay_server.py --csv data/sample/ais_sample.csv --speedup 120
# terminal 2
sbt "runMain dk.darkfleet.streaming.DarkShipAlert localhost 9999 10"
```

### 5. MongoDB serving
```bash
mongod &   # or the course container
# write alerts via MongoDossier.writeAlerts(df), then try MongoDossier.DemoQueries in mongosh
```

## Course requirements checklist

- [x] HDFS storage (scripts/put_to_hdfs.sh, fsck evidence)
- [x] MapReduce **and** Spark
- [x] Wide transformations (groupBy/join in RDD + SQL joins) — explain shuffle in report
- [ ] Scale runs: sample vs week vs month with timing table *(in progress)*
- [ ] ML: train/test split, baseline, precision/recall/AUC *(wire after features land)*
- [ ] Spark UI screenshot with stage explanation *(capture during week run)*
- [x] README reproduction steps (this file)
- [x] No raw data in Git (.gitignore: data/, *.zip)

## Roadmap (course timeline)

| Milestone | Date | Scope |
|---|---|---|
| Zeroth review | Dec 15–19 | proposal ✅ finalised by the team: `docs/BDA_PROJECTPROPOSAL.docx` (figures + animated GIFs embedded) |
| Data & pipeline check | Dec 28–Jan 10 | day+week data in HDFS, MR clean + first aggregates |
| Mid-review | Jan 25–30 | architecture, literature, preprocessing + detectors done |
| Final demo & report | Mar 1–15 | ML comparison, GraphX, streaming demo, 10–15 page report |

## Team

| Name | Roll no | Responsibility |
|---|---|---|
| B Sainath Reddy | CB.SC.U4AIE24309 | ingestion, HDFS/MapReduce, repo lead |
| S Nikhil | CB.SC.U4AIE24351 | Spark SQL + MLlib |
| Adithya U K | CB.SC.U4AIE24302 | streaming + MongoDB |
| Indraneel R | CB.SC.U4AIE24323 | GraphX + benchmarks + report |

## Citations

- Danish Maritime Authority, historical AIS data (aisdata.ais.dk), accessed Dec 2026.
- Apache Spark, Hadoop, MongoDB documentation.
- IMO / press reporting on dark fleets for the problem statement (see docs/BDA_PROJECTPROPOSAL.docx).
