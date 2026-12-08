package dk.darkfleet.ingestion

import dk.darkfleet.Ais
import org.apache.spark.{HashPartitioner, SparkContext}

/**
 * Unit 2 centerpiece: the MapReduce template expressed as Spark RDD
 * transformations - plus the persistence/lineage demos for the report.
 *
 * Same logical job as dk.darkfleet.mr.AisCleanJob (Java/Hadoop), so the
 * benchmark harness can time both and prove "why we moved past classic MR".
 */
object MrTemplateClean {

  /** raw lines -> clean canonical rows "mmsi,ts,lat,lon,sog", one per valid ping */
  def run(sc: SparkContext, input: String, output: String, partitions: Int = 24): Long = {
    val raw = sc.textFile(input)

    // MAP: parse + validate (the Mapper role)
    val parsed = raw.flatMap(Ais.parse)
    val keyed = parsed.map(p => (p.mmsi, p))

    // COMBINE: reduceByKey is Spark's map-side-combine equivalent - aggregate
    // duplicate (mmsi, ts) pings (same report heard by several base stations)
    val deduped = keyed
      .groupBy { case (mmsi, p) => (mmsi, p.ts) }          // shuffle (wide transformation)
      .map { case ((mmsi, _), group) => group.head }        // keep one report per second

    // PARTITION: all pings of a vessel together before per-vessel work
    val byVessel = deduped
      .map { case (_, p) => (p.mmsi, p) }
      .partitionBy(new HashPartitioner(partitions))         // custom partitioning point

    // REDUCE: per-vessel time ordering via sortByKey (secondary-sort equivalent)
    val canonical = byVessel
      .sortByKey(numPartitions = partitions)
      .map { case (_, p) => s"${p.mmsi},${p.ts},${p.lat},${p.lon},${formattableSog(p.sog)}" }

    canonical.saveAsTextFile(output)
    canonical.count()
  }

  private def formattableSog(sog: Double): String =
    if (sog.isNaN) "" else f"$sog%.3f"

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
