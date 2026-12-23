# Dark Fleet Radar — BDA Syllabus Coverage Map

Project: Dark Fleet Radar — Global Maritime Intelligence & Dark-Ship Detection
Course: Big Data Analytics (SEM 6)
Purpose: shows where each syllabus topic is addressed in the project (code vs report).

Legend: **[CODE]** = there is code for it in this repository · **[REPORT]** = covered in report/setup evidence

> **Read this as a plan, not a test report.** "[CODE]" means the code exists and
> compiles. It does not mean it has been run on real data. As of 23 Dec 2026 only
> the cleaning stage and the three detectors have; [docs/RESULTS.md](docs/RESULTS.md)
> tracks what has actually run, and the "Where" column should be re-checked against
> it before any row is claimed in the report or viva.

## UNIT 1 — Big Data Foundations, Hadoop & MapReduce

| Topic | Mapping | Where |
|---|---|---|
| Classification of digital data | AIS pings = semi-structured machine-generated; vessel registry = structured; incident news = unstructured | [CODE] |
| Structured vs unstructured | All three classes handled in different stages | [CODE] |
| Big Data characteristics (5 Vs) | Volume: 100M+ pings; Velocity: live replay; Variety: CSV/registry/graph/geo; Veracity: corrupted pings & spoofed IDs; Value: sanctions-evasion detection | [REPORT] |
| Evolution & definition of Big Data | Manual analyst work → single-machine limits → distributed pipeline | [REPORT] |
| Data Warehouse | Batch layer: fact table (voyages, port calls) + dimensions (vessels, ports, time) = star schema | [CODE] |
| Hadoop ecosystem | HDFS + YARN + MapReduce in ingestion layer | [CODE] |
| Mapper | Parse/validate raw AIS lines → (vessel ID, ping) | [CODE] |
| Reducer | Per-vessel aggregation: counts, first/last seen, speed stats | [CODE] |
| Combiner | Map-side pre-aggregation (busy ferry = thousands of pings/day = real skew) | [CODE] |
| Partitioner | Custom hash partitioner by vessel ID | [CODE] |
| Searching | MR search job: all pings of a suspect MMSI in the archive | [CODE] |
| Sorting | Secondary sort: pings by timestamp within each vessel group | [CODE] |
| Compression | Block vs record compression on HDFS AIS dumps + measurements | [CODE] |
| NoSQL, SQL vs NoSQL | MongoDB (serving) vs Spark SQL (batch) comparison + terms table | [REPORT] |
| Distributed computing challenges | Data skew, stragglers, shuffle cost — evidenced via Spark UI screenshots | [REPORT] |
| HDFS blocks/NameNode/DataNode/replication | fsck output + replication factor of the AIS archive | [REPORT] |
| BASE properties | MongoDB eventual consistency for the alert store | [REPORT] |
| Scala syntax/type inference/params/collections/arrays | All pipeline code in Scala | [CODE] |
| Recursion & tail recursion | Track distance chaining; streaming accumulator (tail-recursive) | [CODE] |
| Higher-order functions | map/filter/reduce/groupBy detector design | [CODE] |
| ConsList | Immutable-track exercise in code appendix | [CODE] |

## UNIT 2 — Scala Objects, RDDs & Spark Core

| Topic | Mapping | Where |
|---|---|---|
| MapReduce template | Canonical Scala MR template = ingestion job skeleton | [CODE] |
| Pattern matching | match on AIS message types during parsing | [CODE] |
| Objects/traits/abstract classes/overriding | abstract class Detector + trait Scoreable; DarkGap/Loitering/SpeedAnomaly detectors override | [CODE] |
| Creating RDDs | sc.textFile(hdfs AIS dumps), sc.parallelize fixtures | [CODE] |
| Lineage & fault tolerance | toDebugString; kill-a-task recompute demo | [CODE] |
| DAG | Spark UI DAG visualizations per stage | [REPORT] |
| Immutability | Transformations return new RDDs; tracks never mutated | [CODE] |
| Task division & partitions | repartition by vessel ID; custom Partitioner | [CODE] |
| Transformations | map, filter, flatMap, groupByKey, reduceByKey, join (tracks ⋈ registry), sortByKey, union | [CODE] |
| Actions | count, collect, take, takeOrdered, saveAsTextFile | [CODE] |
| Lazy evaluation & optimization | Chain transformations → single action → one optimized job demo | [CODE] |
| Formatting & housing data | RDD ↔ HDFS text files → DataFrames/Parquet | [CODE] |
| Persistence | cache() track RDD reused by 4 detectors; MEMORY_ONLY vs MEMORY_AND_DISK benchmark | [CODE] |

## UNIT 3 — DataFrames, Spark SQL, MLlib

| Topic | Mapping | Where |
|---|---|---|
| DataFrames | Voyage/port-call analytics, Catalyst-optimized queries | [CODE] |
| Datasets | Typed Dataset[Voyage], Dataset[Alert] | [CODE] |
| Spark SQL | Window functions (lead/lag over vessel partitions), temporal joins, aggregations | [CODE] |
| Standalone cluster setup | Master + workers on lab machines; documented | [REPORT] |
| spark-shell | Exploratory sessions with transcript screenshots | [REPORT] |
| Core + key/value modules | Pair RDDs feeding the DataFrame pipeline | [CODE] |
| MLlib: bi-class SVM | Suspicious-vessel classifier #1 | [CODE] |
| MLlib: Logistic Regression | Classifier #2; compare precision/recall/ROC; calibrated suspicion score | [CODE] |
| (Bonus) ML Pipelines | Feature vector per vessel + Pipeline + CrossValidator | [CODE] |

## UNIT 4 — MongoDB, Streaming, GraphX

| Topic | Mapping | Where |
|---|---|---|
| Why MongoDB | Schema-flexible vessel metadata; geo queries; write-heavy alerts | [CODE] |
| RDBMS vs MongoDB terms | Terms table mapped to project collections | [REPORT] |
| Mongo data types & query language | BSON dates/geo/arrays; CRUD + $near/$geoWithin + aggregation pipeline | [CODE] |
| Streaming: DStreams/micro-batching | Socket replay of a real AIS day, 10–30s intervals | [CODE] |
| Windowed transformations | Sliding window ping rates per water area | [CODE] |
| Stateful streaming | updateStateByKey/mapWithState: last-seen per vessel → gap detection | [CODE] |
| Checkpointing | Streaming checkpoint dir; restart-recovery demo | [CODE] |
| GraphX: property graph | Vertices: vessels+ports; edges: port-to-port voyages | [CODE] |
| GraphX: operators | subgraph (tankers), mapVertices (suspicion score), aggregateMessages | [CODE] |
| GraphX: PageRank | Most critical ports in the trade network | [CODE] |
| GraphX: connected components | Fleet clusters / co-traveling groups | [CODE] |

## Scorecard

| Unit | Topics covered | In code | In report |
|---|---|---|---|
| Unit 1 | 21/21 | 15 | 6 |
| Unit 2 | 13/13 | 12 | 1 |
| Unit 3 | 9/9 | 7 | 2 |
| Unit 4 | 11/11 | 9 | 2 |
| **Total** | **54/54 (100%)** | **43 (~80%)** | **11 (~20%)** |





import from numpy