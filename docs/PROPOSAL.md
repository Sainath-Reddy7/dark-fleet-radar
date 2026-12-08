# Zeroth Review Proposal — Dark Fleet Radar

*Big Data Analytics (22AIE312) · Zeroth review Dec 15–19, 2026 ·
Team of 3–4 (names/roll numbers to be finalised)*

This document is the content source for the proposal slide deck
(`docs/proposal-deck.pptx`). It follows the nine headings required by
Section 5 of the course handout.

---

## 1. Team and title

**Title:** Dark Fleet Radar — Global Maritime Intelligence & Dark-Ship Detection

| Name | Roll no |
|---|---|
| Butthukuri Sanaith Reddy | _(add)_ |
| _(teammate)_ | _(add)_ |
| _(teammate)_ | _(add)_ |

## 2. Problem statement

Commercial vessels must broadcast AIS position signals (SOLAS V/19). Vessels
evading sanctions, smuggling oil, or fishing illegally switch transponders off
— "going dark" — often near choke points, before covert ship-to-ship
transfers. In 2026 this is an active geopolitical crisis: the IMO tracks a
dark fleet estimated at 1,000+ vessels, the EU has sanctioned dozens of
shadow-fleet tankers, and the US introduced the SHADOW Fleet Sanctions Act
(S.2904). Detection today is largely manual analyst work.

**Our question (specific, testable):** *Can we automatically detect dark-ship
events — AIS silence gaps of underway vessels, loitering rendezvous, and
position-spoofing speed anomalies — from raw AIS archives, and rank the ports
the maritime trade network depends on most?*

Success = detectors run over ≥100M real pings; precision/recall against
deterministic gap labels; alerts fire within seconds in the streaming replay;
scalability timing across sample→week→month.

## 3. Dataset

| Field | Value |
|---|---|
| Name | Danish Maritime Authority (DMA) historical AIS |
| Source | `aisdata.ais.dk` public S3 bucket (verified 2026-12-08) |
| URL pattern | daily zips since Mar 2024 (`YYYY/aisdk-YYYY-MM-DD.zip`, ~0.5–0.8 GB); monthly before |
| Records | ≈20M+ position reports/day; 26 columns (MMSI, lat/lon, SOG, nav status, ship type, draught, destination…) |
| Planned volume | sample: 1 day ≈20M rows → week ≈140M → month ≈600M+ |
| Licence / ethics | Free public vessel telemetry; not personal data; DMA cited; no raw data committed |
| Quirks (cleaning story) | Danish locale: `;`/`,` delimiters, decimal commas, `dd/MM/yyyy HH:mm:ss` timestamps; duplicate reports from overlapping base stations |

## 4. Why big data?

- **Volume:** one day ≈20M rows / ~5 GB CSV; a month ≈600M+ rows — beyond
  single-machine comfort, and the archive spans 2006→present.
- **Velocity:** signals arrive continuously worldwide; dark-ship detection is
  a latency-sensitive streaming problem.
- **Variety:** positional CSV + static vessel metadata + graph structure +
  geo serving.
- **Veracity:** real dirty data — malformed rows, duplicates, spoofed IDs.
- A single-machine pandas baseline on the sample will be timed as the
  baseline for the scale comparison.

## 5. Planned pipeline

(See docs/ARCHITECTURE.md for the diagram.)

Download → HDFS (`/darkfleet/raw`) → **classic MapReduce** clean job
(mapper/combiner/partitioner/secondary sort) → `/darkfleet/clean` →
**Spark RDD** detectors (dark gap, loitering, speed anomaly) →
**DataFrames/Spark SQL** tracks + port calls (window functions, star schema) →
**MLlib** LinearSVC vs Logistic Regression (class-weighted) →
**GraphX** trade-network PageRank → **Spark Streaming** live replay +
dark-ship alarm → **MongoDB** dossiers + geo queries → dashboard.

## 6. Tools and units covered

HDFS + MapReduce (U1) · Scala functional + OOP (U1–2) · Spark RDDs,
persistence, lineage (U2) · DataFrames/Datasets/Spark SQL/MLlib SVM+LR (U3) ·
MongoDB, Spark Streaming, GraphX (U4). Full topic-by-topic matrix:
SYLLABUS_COVERAGE_MAP.md (54/54 topics, ~80% in code).

## 7. Evaluation plan

- **Detection quality:** precision/recall/AUC vs deterministic gap labels;
  baseline = rule-only detector (no ML) and a single-machine pandas run.
- **Streaming:** end-to-end alert latency (target < 30 s from silence onset).
- **Scalability:** runtime vs input size (day → week → month), classic MR vs
  RDD vs DataFrame on the same job, Spark UI stage/shuffle analysis, cache
  hit timing.
- **Graph:** sanity-check PageRank top ports vs known Baltic hub rankings.

## 8. Work split and schedule

| Member | Owns |
|---|---|
| Sanaith Reddy | ingestion, HDFS/MapReduce, repo/CI hygiene |
| _(teammate)_ | Spark SQL + MLlib + evaluation |
| _(teammate)_ | Streaming + MongoDB + demo assets |
| _(teammate, if 4)_ | GraphX + benchmarks + report |

| Week (course milestone) | Deliverable |
|---|---|
| Dec 15–19 (zeroth) | this proposal, repo scaffolded (done) |
| Dec 28–Jan 10 (data check) | day+week in HDFS, clean job + first aggregates |
| Jan 25–30 (mid) | detectors + SQL + ML results on sample & week |
| Mar 1–15 (final) | graph + streaming demo, report, viva |

## 9. Risks and backup plan

| Risk | Mitigation |
|---|---|
| Month-scale download/storage too large for hardware | week-scale (≈4 GB) is the committed deliverable; day-scale (0.6 GB) always works |
| Docker cluster memory limits (handout pitfall) | set YARN/Docker memory explicitly; local[*] fallback for dev |
| No labelled ground truth for "suspicious" | deterministic gap/loitering events provide labels; ML validates on subtler features |
| Dashboard time sink | console + mongosh demo is the floor; web map only if time allows |
| Data quality surprises | parser already handles delimiter/decimal-comma/duplicates; malformed-line counters track health |
