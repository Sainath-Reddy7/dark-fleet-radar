package dk.darkfleet

import scala.io.Source
import org.apache.spark.sql.SparkSession

/**
 * Batch driver: cleaning stage, then the three detectors, end to end.
 *
 * The detectors read the canonical table the cleaning stage wrote, exactly as
 * they would read /darkfleet/clean from HDFS.
 *
 * usage (input may be a comma-separated list of raw AIS files or an HDFS directory):
 *   sbt "runMain dk.darkfleet.App data/sample/ais_sample.csv out"
 *   sbt "runMain dk.darkfleet.App data/days/aisdk-2025-01-15.csv out/day-2025-01-15"
 *   sbt "runMain dk.darkfleet.App data/days/aisdk-2025-01-15.csv out/on-4-cores local[4]"
 *
 * The optional third argument is the Spark master. Use it for the scaling
 * study: the same input on local[1], local[4] and local[*].
 */
object App {

  def main(args: Array[String]): Unit = {
    val input  = if (args.length > 0) args(0) else "data/sample/ais_sample.csv"
    val output = if (args.length > 1) args(1) else "out"
    val master = if (args.length > 2) args(2) else "local[*]"

    val spark = SparkSession.builder()
      .master(master)
      .appName("dark-fleet-radar")
      .getOrCreate()
    val sc = spark.sparkContext
    val t0 = System.nanoTime()

    println(s"[1/3] cleaning: $input")
    val stats = ingestion.MrTemplateClean.run(sc, input, s"$output/clean")
    println(f"[1/3] ${stats.rawRows}%,d raw rows -> ${stats.cleanRows}%,d clean pings " +
      f"(${stats.rejectedRows}%,d rejected) in ${stats.seconds}%.0f s")

    println("[2/3] detectors over the clean table")
    val shipRows = sc.longAccumulator("pings from ships")
    val shipsSeen = sc.longAccumulator("ships")     // one track per ship: see core.Tracks
    // Ships only: a base station or a navigation buoy that falls silent is a
    // receiver outage, not a dark ship.
    val detectors: Seq[core.Detector] = Seq(
      new core.DarkGapDetector(),
      new core.LoiteringDetector(portGeofences = portGeofences()),
      new core.SpeedAnomalyDetector())
    // Secondary sort again: each ship's track arrives consecutive and sorted, and
    // is handed to the detectors one ship at a time (see core.Tracks). Each alert
    // keeps its ship's AIS class: Class B sets are not required to be switched on,
    // so a silent Class B ship means something different from a silent Class A one.
    val typed = sc.textFile(s"$output/clean/part-*")
      .flatMap(Ais.parseClean)
      .filter(_.mobileType.startsWith("Class "))
      .map { p => shipRows.add(1); ((p.mmsi, p.ts), p) }
      .repartitionAndSortWithinPartitions(
        new core.StationPartitioner(sc.defaultParallelism * 8))
      .mapPartitions { rows =>
        val tracks = core.Tracks.fromSorted(rows.map(_._2)).map { track =>
          shipsSeen.add(1); track
        }
        tracks.flatMap(track => detectors.flatMap(_.detect(track))
          .map(alert => (alert, track.head.mobileType)))
      }
      .collect()
    val alerts = typed.map(_._1)
    println(f"[2/3] ${shipRows.value}%,d pings from ${shipsSeen.value}%,d ships (Class A / Class B)")

    val pw = new java.io.PrintWriter(s"$output/alerts.csv")
    try {
      pw.println("mmsi,kind,start_ts,end_ts,metric,mobile_type,details")
      typed.foreach { case (a, mobileType) => pw.println(
        f"${a.mmsi},${a.kind},${a.startTs},${a.endTs},${a.metric}%.3f,$mobileType," +
          a.details.replace(',', ';')) }
    } finally pw.close()
    println(s"[2/3] ${alerts.length} alerts -> $output/alerts.csv")
    for (kind <- Seq("DARK_GAP", "LOITERING", "SPEED_ANOMALY")) {
      val ofKind = typed.filter(_._1.kind == kind).sortBy(-_._1.metric)
      val classA = ofKind.count(_._2.startsWith("Class A"))
      println(f"  $kind%-14s ${ofKind.length}%,d alerts on ${ofKind.map(_._1.mmsi).distinct.size}%,d ships " +
        f"($classA%,d of the alerts from Class A ships)")
      ofKind.take(8).foreach { case (a, _) => println(s"      mmsi ${a.mmsi}  ${a.details}") }
    }

    println(f"[3/3] done in ${(System.nanoTime() - t0) / 1e9}%.0f s")
    spark.stop()
  }

  /** Port geofences shipped with the job: (lat, lon, radius_km) per line of ports.csv.
    * Read strictly (toList) so nothing holding the file ends up inside a Spark closure. */
  def portGeofences(): Seq[(Double, Double, Double)] = {
    val src = Source.fromResource("ports.csv")
    try src.getLines().drop(1).filter(_.trim.nonEmpty).map { line =>
      val f = line.split(",")
      (f(2).toDouble, f(3).toDouble, f(4).toDouble)
    }.toList
    finally src.close()
  }
}
