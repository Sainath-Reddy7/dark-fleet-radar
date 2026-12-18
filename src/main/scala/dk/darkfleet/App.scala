package dk.darkfleet

import org.apache.spark.sql.SparkSession

/**
 * Batch driver: runs the full batch pipeline end-to-end (course pitfall
 * advice: "Run an end-to-end version early, even a crude one").
 *
 * usage:
 *   sbt "runMain dk.darkfleet.App data/sample/ais_sample.csv out"
 */
object App {
  def main(args: Array[String]): Unit = {
    val input  = if (args.length > 0) args(0) else "data/sample/ais_sample.csv"
    val output = if (args.length > 1) args(1) else "out"

    val spark = SparkSession.builder()
      .master("local[*]")
      .appName("dark-fleet-radar")
      .getOrCreate()

    println(s"[1/3] ingest+clean: $input")
    val cleanCount = ingestion.MrTemplateClean.run(
      spark.sparkContext, input, s"$output/clean")

    println(s"[1/3] clean pings: $cleanCount")

    println("[2/3] detectors over RDDs")
    val sc = spark.sparkContext
    val alerts = sc.textFile(s"$output/clean/part-*")
      .flatMap(Ais.parseClean)
      .map(p => (p.mmsi, p))
      .groupByKey()
      .flatMap { case (mmsi, ps) =>
        val sorted = ps.toSeq.sortBy(_.ts)
        new core.DarkGapDetector().detect(sorted) ++
          new core.LoiteringDetector().detect(sorted) ++
          new core.SpeedAnomalyDetector().detect(sorted)
      }
    val alertRows = alerts.collect()
    println(s"[2/3] alerts fired: ${alertRows.size}")
    val pw = new java.io.PrintWriter(new java.io.File(s"$output/alerts.csv"))
    pw.println("mmsi,kind,start_ts,end_ts,metric,details")
    alertRows.foreach(a => pw.println(
      s"${a.mmsi},${a.kind},${a.startTs},${a.endTs},${a.metric}%.3f,${a.details.replace(',', ';')}"))
    pw.close()
    println(s"[2/3] alerts saved -> $output/alerts.csv")
    alertRows.take(20).sortBy(-_.metric).foreach(a =>
      println(f"  ${a.kind}%-14s mmsi=${a.mmsi}%-10d ${a.details}"))

    println("[3/3] done - streaming demo: scripts/replay_server.py + DarkShipAlert")
    spark.stop()
  }
}
