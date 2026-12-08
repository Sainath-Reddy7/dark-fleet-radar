# System Architecture

## Lambda-style pipeline

```
                          ┌─────────────────────────────────────────┐
                          │              BATCH LAYER                │
  DMA AIS daily zips      │  HDFS  →  MapReduce (AisCleanJob)       │
  (S3: aisdata.ais.dk) ──►│        →  Spark RDD detectors           │
  ~0.6 GB/day             │        →  DataFrame/SQL (tracks, ports) │
  ≈20M pings/day          │        →  MLlib (LinearSVC vs LogReg)   │
                          │        →  GraphX (trade graph, PageRank)│
                          └──────────────────┬──────────────────────┘
                                             │ vessel profiles + alerts
                                             ▼
                          ┌─────────────────────────────────────────┐
   replay_server.py ─────►│           SPEED LAYER                   │
   (socket, speedup x N)  │  Spark Streaming (10s micro-batches)    │
                          │   updateStateByKey last-seen per vessel │
                          │   → DARK SHIP alerts                    │
                          └──────────────────┬──────────────────────┘
                                             ▼
                          ┌─────────────────────────────────────────┐
                          │           SERVING LAYER                 │
                          │  MongoDB: alerts, dossiers, 2dsphere    │
                          │  Demo: map + alert feed                 │
                          └─────────────────────────────────────────┘
```

## Stage notes

1. **Ingestion (U1).** Raw daily zips land in HDFS (`/darkfleet/raw`). The Java
   `AisCleanJob` is the classic-MR pass: mapper validates Danish-locale CSV,
   combiner dedups same-second reports from overlapping base stations, custom
   partitioner + secondary sort deliver each vessel's pings time-ordered to one
   reducer, which writes canonical `mmsi,ts,lat,lon,sog` rows to
   `/darkfleet/clean`. Counters report malformed/duplicate stats.

2. **RDD layer (U2).** `MrTemplateClean` expresses the same job as Spark
   transformations (the MR-vs-Spark benchmark pair). `Detector` subclasses
   (dark gap, loitering, speed anomaly) run per-vessel over grouped pair RDDs.
   Lineage (`toDebugString`), persistence benchmarks and a task-kill recovery
   demo live here — report evidence.

3. **SQL + ML (U3).** `VoyageSQL` builds per-vessel tracks with `lead/lag`
   window functions, geofences port calls against `ports.csv`, and exposes the
   voyage/port star schema. `SuspicionModel` trains LogisticRegression and
   LinearSVC (the syllabus's bi-class SVM) with class weights, 70/30 split,
   precision/recall/AUC.

4. **Graph (U4).** `TradeGraph` builds the port-to-port voyage graph: PageRank
   ranks critical ports, connected components find network clusters,
   `aggregateMessages` computes port traffic, `subgraph` isolates the busy
   backbone.

5. **Streaming (U4).** `replay_server.py` re-broadcasts a real day of AIS over
   TCP at configurable speedup. `DarkShipAlert` maintains state per vessel and
   fires when an underway vessel goes silent beyond the threshold
   (checkpointed).

6. **Serving (U4).** Alerts and vessel dossiers persist to MongoDB; geo-indexed
   queries answer "what happened near this choke point?".

## Design decisions (viva answers)

- **Why Lambda?** Historical truth (batch, recomputable) vs low-latency alarms
  (speed layer) have different latency/consistency needs — the canonical
  justification from the big-data literature.
- **Why MongoDB?** Schema-flexible dossiers, write-heavy alerts, geo queries;
  BASE acceptable (late alert update never corrupts an immutable dossier).
- **Why classic MR at all?** Unit 1 requirement + the honest benchmark story:
  same job in MR vs RDD vs DataFrame shows why the ecosystem moved on.
- **Why Scala?** Spark-native, and GraphX is Scala-only (course handout notes
  this too).
