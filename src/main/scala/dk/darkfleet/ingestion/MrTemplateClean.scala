package dk.darkfleet.ingestion

import dk.darkfleet.Ais
import dk.darkfleet.core.StationPartitioner
import org.apache.spark.SparkContext

/** Counts from one run of the cleaning job. */
final case class CleanStats(rawRows: Long, rejectedRows: Long, cleanRows: Long, seconds: Double)

/**
 * Unit 2 centerpiece: the MapReduce template expressed as Spark RDD
 * transformations - plus the persistence/lineage demos for the report.
 *
 * Same logical job as dk.darkfleet.mr.AisCleanJob (Java/Hadoop), so the
 * benchmark harness can time both and prove "why we moved past classic MR".
 */
object MrTemplateClean {

  /**
   * Raw AIS lines -> canonical table (one row per ship per second).
   *
   * Nothing runs until the single action at the end: the steps below only
   * extend the DAG (lazy evaluation). Row counts come from accumulators, so
   * the data is read and cleaned exactly once.
   */
  def run(sc: SparkContext, input: String, output: String,
          partitions: Int = 0): CleanStats = {
    val rawRows = sc.longAccumulator("raw rows")
    val rejectedRows = sc.longAccumulator("rows without a usable position")
    val cleanRows = sc.longAccumulator("clean pings")
    val n = if (partitions > 0) partitions else sc.defaultParallelism * 4

    // MAP: parse + validate (the Mapper role). On the real archive about 0.5 % of
    // rows carry no position fix and are dropped here; the header line is too.
    val parsed = sc.textFile(input).flatMap { line =>
      rawRows.add(1)
      Ais.parse(line) match {
        case Some(p) => Iterator.single(p)
        case None => rejectedRows.add(1); Iterator.empty
      }
    }

    // COMBINE: reduceByKey merges duplicates map-side, like a MapReduce combiner.
    // About 48 % of rows repeat a position the same station already reported in
    // the same second (99.2 % of them byte-identical in position); keep one.
    val deduped = parsed
      .map(p => ((p.mmsi, p.ts), p))
      .reduceByKey((first, _) => first, n)

    // PARTITION + SORT: every ping of one station to one partition, ordered by
    // station and time inside the shuffle. This is the secondary sort of the MR
    // job, and it is why the job scales: the reducer streams sorted records with
    // a flat memory footprint instead of holding a partition's groups at once
    // (which exhausted a 4 GB heap on eight days of data). The partitioner is
    // keyed on station id only; see StationPartitioner for why.
    val canonical = deduped
      .repartitionAndSortWithinPartitions(new StationPartitioner(n))
      .mapPartitions(_.map { case (_, p) =>
        cleanRows.add(1); Ais.toCanonical(p)
      }, preservesPartitioning = true)

    val t0 = System.nanoTime()
    canonical.saveAsTextFile(output)
    CleanStats(rawRows.value, rejectedRows.value, cleanRows.value,
      (System.nanoTime() - t0) / 1e9)
  }

  // ---- report demos (call from spark-shell, screenshot for the report) ----

  /** Lineage: the DAG of transformations (Unit 2 "lineage & fault tolerance"). */
  def lineageOf(sc: SparkContext, input: String): String =
    sc.textFile(input).flatMap(Ais.parse).map(p => (p.mmsi, p)).toDebugString

  /** Persistence benchmark: reuse without recompute (Unit 2 "persistence"). */
  def persistenceDemo(sc: SparkContext, input: String): (Long, Long) = {
    val pings = sc.textFile(input).flatMap(Ais.parse).cache()
    val count1 = pings.count()          // computes + caches
    val count2 = pings.count()          // served from cache - compare job times in UI
    (count1, count2)
  }
}
