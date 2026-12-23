# System Architecture

> **Status (23 Dec 2026).** This is the design. Stages 1 and 2 have run on real
> data on a laptop with Spark in local mode (the Spark cleaning stage and the
> three detectors). HDFS, the Java MapReduce job, stages 3 to 6 and the
> benchmark items have not been run yet. What has been measured, and what the
> results mean, is in [RESULTS.md](RESULTS.md).

## Lambda-style pipeline

```
                          ┌─────────────────────────────────────────┐
                          │              BATCH LAYER                │
  DMA AIS daily files     │  HDFS  →  MapReduce (AisCleanJob)       │
  (S3: aisdata.ais.dk) ──►│        →  Spark RDD detectors           │
  3.6 GB CSV/day          │        →  DataFrame/SQL (tracks, ports) │
  ≈20M rows/day           │        →  MLlib (LinearSVC vs LogReg)   │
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

1. **Ingestion (U1).** *Run on real data.* The extracted CSV is cleaned into
   a canonical table with one row per station per second:
   `mmsi,ts,lat,lon,sog,nav_status,mobile_type`. In Spark
   (`MrTemplateClean`) this is `flatMap` (parse and validate), `reduceByKey`
   (drop same-second repeats, like a combiner) and `groupByKey` followed by a
   time sort inside the group (the partitioner and secondary sort). The Java
   `AisCleanJob` expresses the same job as classic MapReduce and has not been
   run yet. On HDFS the raw files go to `/darkfleet/raw` and the table to
   `/darkfleet/clean`.

2. **RDD layer (U2).** *Run on real data.* The three detectors (dark gap,
   loitering, speed anomaly) run per ship over a grouped pair RDD read from
   the canonical table, on Class A and Class B traffic only. Each extends the
   abstract `Detector` class. `lineageOf` and `persistenceDemo` exist for the
   lineage and `cache()` evidence and have not been exercised.

3. **SQL + ML (U3).** *Written, not run.* `VoyageSQL` builds per-vessel tracks
   with `lead`/`lag` window functions, geofences port calls against
   `ports.csv`, and exposes a voyage/port star schema. `SuspicionModel`
   trains LogisticRegression and LinearSVC (the syllabus's bi-class SVM) with
   class weights and a 70/30 split, reporting precision, recall and AUC.

4. **Graph (U4).** *Written, not run.* `TradeGraph` builds the port-to-port
   voyage graph: PageRank ranks critical ports, connected components find
   network clusters, `aggregateMessages` computes port traffic, `subgraph`
   isolates the busy backbone.

5. **Streaming (U4).** *Written, not run.* `replay_server.py` re-broadcasts a
   real day of AIS over TCP at configurable speedup. `DarkShipAlert` keeps
   state per vessel and fires when an underway vessel goes silent past its
   threshold (checkpointed).

6. **Serving (U4).** *Written, not run.* Alerts and vessel dossiers persist to
   MongoDB; geo-indexed queries answer "what happened near this choke point?".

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
- **Why ships only?** A base station or buoy that falls silent is a receiver
  outage, not a dark ship. The archive contains 68 base stations and 241 buoys.
