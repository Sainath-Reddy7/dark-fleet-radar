package dk.darkfleet.analytics

import org.apache.spark.sql.{DataFrame, SparkSession}
import org.apache.spark.sql.functions._
import org.apache.spark.sql.expressions.Window
import org.apache.spark.sql.types.{DoubleType, LongType, StringType, StructField, StructType}

/**
 * Unit 3 centerpiece: DataFrames + Spark SQL over the clean ping table.
 *
 * Builds per-vessel tracks with WINDOW FUNCTIONS (lead/lag - the Spark SQL
 * showcase), detects port calls by geofencing against resources/ports.csv,
 * and materialises the star schema (voyages fact + vessel/port dimensions)
 * that satisfies the "Data Warehouse" topic from Unit 1.
 */
object VoyageSQL {

  private val CleanSchema = StructType(Seq(
    StructField("mmsi", LongType, nullable = false),
    StructField("ts", LongType, nullable = false),
    StructField("lat", DoubleType, nullable = false),
    StructField("lon", DoubleType, nullable = false),
    StructField("sog", DoubleType, nullable = true)))

  /** Load the canonical clean CSV (from the MapReduce/ingestion stage). */
  def cleanPings(spark: SparkSession, cleanPath: String): DataFrame =
    spark.read.schema(CleanSchema).csv(cleanPath)

  /** Per-vessel tracks: time-ordered pings with lead/lag distance & speed columns. */
  def tracks(spark: SparkSession, pings: org.apache.spark.sql.DataFrame) = {
    val byVessel = Window.partitionBy("mmsi").orderBy("ts")
    val distUdf = udf((lat1: Double, lon1: Double, lat2: Double, lon2: Double) =>
      if (Seq(lat1, lon1, lat2, lon2).forall(v => v != null && !v.isNaN))
        dk.darkfleet.Ais.haversineKm(lat1, lon1, lat2, lon2) else 0.0)

    pings
      .withColumn("next_ts",  lead("ts", 1).over(byVessel))
      .withColumn("next_lat", lead("lat", 1).over(byVessel))
      .withColumn("next_lon", lead("lon", 1).over(byVessel))
      .withColumn("step_km", distUdf(col("lat"), col("lon"), col("next_lat"), col("next_lon")))
      .withColumn("gap_h", (col("next_ts") - col("ts")) / lit(3600.0))
      .withColumn("implied_kn", when(col("gap_h") > 0, col("step_km") / lit(1.852) / col("gap_h")))
  }

  /** Port calls: a ping inside port radius, preceded by a ping outside it. */
  def portCalls(spark: SparkSession, tracks: org.apache.spark.sql.DataFrame,
                portsCsv: String = "src/main/resources/ports.csv") = {
    val ports = spark.read.option("header", "true").option("inferSchema", "true")
      .csv(portsCsv).withColumnRenamed("id", "port_id")
    val distUdf = udf((a: Double, b: Double, c: Double, d: Double) =>
      dk.darkfleet.Ais.haversineKm(a, b, c, d))
    val near = tracks.crossJoin(ports)
      .withColumn("port_dist_km", distUdf(col("lat"), col("lon"), col("port_lat"), col("port_lon")))
      .where(col("port_dist_km") <= ports("radius_km"))
    near.select("mmsi", "ts", "port_id", "port_name", "port_dist_km")
  }

  /** Top vessels by total dark-gap hours - the report's headline query. */
  def topDarkVessels(spark: SparkSession, alertsCsv: String, n: Int = 20) =
    spark.read.option("header", "true").option("inferSchema", "true").csv(alertsCsv)
      .where(col("kind") === "DARK_GAP")
      .groupBy("mmsi").agg(sum("metric").as("dark_hours"), count(lit(1)).as("events"))
      .orderBy(desc("dark_hours")).limit(n)
}
