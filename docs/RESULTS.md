# Results so far: data and pipeline check

Measured on the real archive: `aisdk-2025-01-15.zip`, one day of Danish straits
AIS. Laptop: 16 logical cores, 15.8 GB RAM, Windows, Spark 3.5.1 in local mode.

Every number below comes from a script in this repository. Where to look:

| What | Script | Output |
|---|---|---|
| Row count, timing of a one-core pass | `scripts/first_look.py` | `data/first_look_report.json` |
| Station types, skew, repeats, rejections | `scripts/day_profile.py` | `data/day_profile.json` |
| Pipeline run and alerts | `sbt "runMain dk.darkfleet.App ..."` | `out/<run>/alerts.csv` |
| Alert breakdown | `scripts/summarize_alerts.py` | printed |

## Numbers this file replaces

The 19 December version of this file contained figures that turned out to be
wrong once checked against the data. Do not reuse them in the report or slides.

| Was written on 19 Dec | What the data shows |
|---|---|
| 3,888 unique vessels | **3,564 ships** (2,829 Class A, 735 Class B), plus 241 buoys, 68 base stations, 55 man-overboard devices, 8 SAR aircraft, 3 transponders: 3,939 MMSIs in all |
| Busiest vessel 2579999, 133x skew | 2579999 is a **base station**. Among ships: busiest 70,279 messages against a median of 1,951, a **36x** skew |
| 98,124 malformed rows | 98,124 rows with **no position fix** (AIS sends latitude 91 when there is none). All 98,124 are of this kind; none are corrupt |
| Duplicates caused by overlapping base stations | 48 % of rows repeat a position the same station reported in the same second; 99.2 % of repeats carry an identical position. That is consistent with one transmission being received several times, but the file has no receiver ID, so the cause cannot be confirmed |
| 357 speed alerts, top hit 169 kn | GPS jitter between reports a few seconds apart. **0 alerts** after the fix |
| The dev sample spans about 90 seconds | It spans the **first 16 minutes** of the day (00:00:00 to 00:15:57) |
| One day is about 5 GB of CSV | **3.63 GB** |

The same corrections apply to the proposal document, which quotes "~5 GB CSV"
and "duplicate reports from overlapping base stations".

## The dataset, measured

| Metric | Value |
|---|---|
| File | 630 MB zipped, 3.63 GB CSV, 26 columns, comma-delimited with dot decimals |
| Timestamps | 00:00:00 to 23:59:58 of 15 Jan 2025, `dd/MM/yyyy HH:mm:ss` |
| Rows | 19,914,968 |
| Rows with a usable position | 19,816,844 (98,124 have none) |
| Ships | 3,564 sent messages; 3,526 of them at least once with a usable position |
| Rows from ships | 18,334,947 (92.1 %); base stations 7.0 %; buoys 0.8 % |
| Same-second repeats | 48.4 % of rows (measured on a 5 % MMSI sample) |
| Repeats with an identical position | 99.2 % |
| Busiest ship against median (Class A) | 70,279 against 1,951 messages, 36x |
| Share of Class A rows from the busiest 10 % of ships | 43.3 % |

Per-ship rows after cleaning: 10,235,191 pings in total, 9,758,930 of them from
ships.

## Timing

| Job | Input | Wall time | Cores | Heap |
|---|---|---|---|---|
| Python, one pass, counting only | 19,914,968 rows | 161 s (124,000 rows/s) | 1 | |
| Python, one pass, full profile | 19,914,968 rows | 113 to 131 s | 1 | |
| Spark cleaning, first design | 19,914,969 lines | 92 to 96 s | 16 | 4 GB |
| Spark cleaning, streaming design | 19,914,969 lines | 44 to 47 s | 16 | 6 GB |
| Spark end to end, first design | 19,914,969 lines | 145 to 156 s | 16 | 4 GB |
| Spark end to end, streaming design | 19,914,969 lines | 59 s | 16 | 6 GB |
| Spark end to end, streaming design, eight days | 186,952,731 lines | 647 s | 16 | 6 GB |
| Spark end to end, dev sample, first design | 200,001 lines | 11 s | 16 | 4 GB |

The first and streaming designs produce byte-identical alerts on one day (all
1,696 compared). See "What happened when the data grew" below for the
difference between them.

These are not like for like with Python. The Python passes only count; Spark
also deduplicates, sorts, writes about 1 GB of clean table and runs three
detectors, and it uses 16 cores to Python's one. A fair core-for-core
comparison is the scaling study still to do: the same input on `local[1]`,
`local[4]` and `local[*]`.

## Format: what we assumed and what the file contains

| Assumption in our parsers | What the 2025 file contains | How it is handled |
|---|---|---|
| `;` or `,` delimiter | comma | detected per line |
| decimal commas | dot decimals in 2025 files | both parse |
| `dd/MM/yyyy HH:mm:ss` | confirmed | explicit format |
| header | `# Timestamp,...`, 26 columns, matching the DMA readme | rejected by the parser like any row without a position |
| missing values | `Unknown`, empty fields | missing numerics read as absent |
| nothing | latitude 91 means "no position fix" | rejected: 0.49 % of rows |
| nothing | rare corrupted positions, for example one report out of 14,716 with the latitude sign flipped | kept, then flagged by the speed detector |
| nothing | `Type of mobile` includes base stations and buoys | detectors run on Class A and Class B only |

## What the detectors found on the full day

Three detectors ran over all 3,564 ships for one day. The counts say very
different things about each detector, and the differences matter.

**Dark gap: 59 alerts on 57 ships.** The ship was moving, then silent for more
than 6 hours, then seen again. Median silence 9.3 hours, longest 20.1 hours.
26 of the 59 reappeared within 20 km of where they went silent.

This is the detector the project is built around, and these are candidates, not
findings. A ship that sails out of receiver range and comes back looks the same
in the data as one that switched its transponder off. Some of the alerts sit in
German waters at the edge of the Danish receiver network, where that is the
more likely explanation. One day of data also cuts every gap off at 24 hours
and cannot see a gap that crosses midnight; the eight-day run is next.

**Loitering: 1,370 alerts on 971 ships.** Not usable yet. 971 is about a
quarter of all ships, which is far too many to be rendezvous. Most are ships
lying at a berth or in an anchorage that never set their status to "At
anchor". Our port list has 15 ports, so almost every harbour counts as open
water. The detector works as specified; what it specifies is not selective.
It needs a complete list of ports and anchorages before its alerts mean
anything.

**Speed: 267 alerts on 95 ships.** A position jump of at least 1 km that the
reported speed cannot explain. 39 % of these are jumps of 100 km or more, and
most of the rest are the same kind: 91 km in 8 seconds, 70 km in 2 seconds.
These are faulty GPS reports. A handful in the 1 to 20 km range are worth a
look, but nothing here is evidence of spoofing on its own.

Per-ship alert lists stay out of this repository. They are in `out/<run>/alerts.csv`
on the machine that ran the job.

## Eight days (15 to 22 January 2025)

186,952,731 raw rows (34 GB of CSV) became 84,466,230 clean pings, 80,204,421 of
them from 7,923 ships: 6,509 Class A and 1,414 Class B.

**It runs at this scale now.** 537 s of cleaning and 647 s end to end. One day
takes 59 s, so 9.4 times the rows took 11.0 times the time: cost grows in
proportion to the data, with no sign of the wall the first design hit.

**Dark gaps: 2,503 on 1,729 ships**, now including silences that cross midnight.
Median silence 19.5 hours; 803 under 12 hours, 673 from 12 to 24 hours, 863 from
one to three days, 164 over three days. Half reappeared within 20 km of where
they went silent.

Tightening the test shrinks the list but does not make it small:

| Silence of at least | Reappeared | Gaps | Ships | Ships with two or more |
|---|---|---|---|---|
| 6 h | anywhere | 2,503 | 1,729 | 526 |
| 6 h | within 20 km | 1,265 | 894 | 249 |
| 12 h | within 20 km | 801 | 628 | 136 |
| 24 h | within 20 km | 397 | 370 | 23 |
| 24 h | within 5 km | 248 | 235 | 13 |

**The finding that matters: a quarter of all commercial ships look like this.**
2,391 of the gaps (95 %) come from Class A ships, and 1,652 of the 6,509 Class A
ships (25 %) have at least one. Only 77 of 1,414 Class B ships (5 %) do. A
quarter of commercial traffic is far too many to be ships switching their
transponders off.

The likelier explanation is receiver coverage. The archive records where a ship
was *heard*, not where it *could* have been heard. A ship that enters a harbour,
a river or another country's waters and comes back out vanishes and reappears
exactly as a dark ship does. The one-day candidates included ships in the Elbe,
outside the Danish receiver network.

So the detector is doing what it was specified to do, and the specification is
not yet enough to separate the two cases. What is missing is a map of where
reception is reliable. That can be built from the data itself: count how many
different ships are heard in each cell of a grid each day. A ship that falls
silent inside a well-heard cell is worth far more attention than one at the
fringe. That is the next piece of work on the detector.

**Loitering: 8,024 on 2,229 ships.** Same problem as on one day; the detector
is not selective without a complete port and anchorage list.

**Speed: 3,271 on 701 ships.** 38 % are jumps of 100 km or more: faulty GPS
reports, as on one day. 423 ships jumped once, 186 two to four times, 92 five
times or more.

## What changed in the code, and why

| Change | Reason |
|---|---|
| Speed detector requires a jump of at least 1 km | Position wobble between reports 1 to 5 s apart produced 357 false alerts, including a "169 knot" alert that was 87 m in 1 s |
| Speed detector compares against the higher of the two reported speeds | A ship moving normally while its speed field still reads 0 is not jumping; this removed 30 alerts |
| Loitering detector restarts its segment when the ship moves | The anchor point was fixed to the ship's first ping, so a ship could only be caught if it was stationary from the start of its track |
| Loitering detector skips segments declared "At anchor" or "Moored", and those with a silence over 30 minutes | Separate waiting ships from drifting ones |
| The clean table carries navigational status and station type | The detectors need both, and they read the clean table rather than the raw file |
| Detectors run on Class A and Class B only | A base station or buoy that falls silent is a receiver outage, not a dark ship |
| Cleaning runs as one action, counted with accumulators | The previous version computed the whole job twice |
| Cleaning and detectors sort in the shuffle and stream the result | The first design ran out of memory on eight days; see below |
| A partitioner keyed on station id only | Spark's default scattered each ship's pings by time; see below |
| `put_to_hdfs.sh` uploads the extracted CSVs | Spark cannot read inside a zip, so the old script loaded data the pipeline could not use |

## What happened when the data grew

**Eight days exhausted the memory.** The first design fitted for one day. On
eight days (34 GB of CSV) it ran for ten minutes and then crashed with
`OutOfMemoryError` in the cleaning stage, inside a 4 GB heap, writing nothing.
The cause was `groupByKey`: before sorting, it held every record of a partition
in memory at once, for 16 partitions at the same time. The amount held grows
with the number of days, so no fixed heap would have carried a month.

**The fix: sort in the shuffle, then stream.** Both stages now use
`repartitionAndSortWithinPartitions`: each ship's records go to one partition
and arrive already in time order, so the job reads one ship's track at a time
and never holds the rest. Memory no longer depends on how many days are read.
As a side effect one day got faster: 59 s end to end instead of 145 s.

**The fix introduced a bug, caught by rerunning one day.** The first version
used Spark's `HashPartitioner`, which hashes the whole key. The key is
(ship, timestamp), so one ship's pings were scattered across partitions by
time. Every track was cut into pieces, and every break looked like a ship going
silent: the one-day run reported 10,866 dark gaps instead of 59. The
replacement, `StationPartitioner`, partitions on the ship alone. With it, the
output is identical to the old implementation. This is the same reason the
MapReduce job has a partitioner of its own, and it is worth a paragraph in the
report.

**Lesson for the team:** after changing how data flows, rerun a day whose
answer is already known and compare the alerts line by line, not just the
counts.

## What is not done yet

- **A reception-coverage map**, so that a silence inside a well-covered area
  can be ranked above one at the fringe. Without it the dark-gap list cannot
  separate a ship that switched off from one that was simply not received.
- **HDFS.** Everything so far ran on the local filesystem. Docker 29 is
  installed on the laptop but not running. `scripts/put_to_hdfs.sh` is rewritten
  and has not been run against a real NameNode.
- **The classic Java MapReduce job** (`AisCleanJob`) has not been run on real
  data, so there is no MapReduce-against-Spark comparison yet.
- **Core-count scaling** (`local[1]` against `local[4]` against `local[*]`).
- **Port and anchorage reference** for the loitering detector.
- **Streaming, GraphX, MLlib and MongoDB** are written and compile, but have
  not been run on real data.

## Next

1. Build the reception-coverage grid and use it to rank dark gaps.
2. Scaling study on one day of data: 1, 4 and 16 cores (`scripts/scaling_study.sh`).
3. Start Docker, load the CSVs into HDFS, capture the paths and block report.
4. Run `AisCleanJob` on HDFS and time it against the Spark cleaning stage.
