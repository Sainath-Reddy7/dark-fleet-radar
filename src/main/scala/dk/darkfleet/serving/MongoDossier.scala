package dk.darkfleet.serving

import com.mongodb.client.model.Indexes
import com.mongodb.spark.MongoSpark
import org.apache.spark.sql.{DataFrame, SaveMode, SparkSession}

/**
 * Unit 4 NoSQL layer: MongoDB as the serving store.
 *
 * Why MongoDB here (the viva answer): vessel dossiers are schema-flexible
 * (tankers have draught/destination, fishing boats do not), the alert feed is
 * write-heavy, and "what happened near (lat, lon)?" is a 2dsphere geo query -
 * none of which fit a fixed relational schema comfortably. BASE trade-offs
 * are acceptable: a late alert update never corrupts an immutable dossier.
 */
object MongoDossier {

  def sparkWithMongo(uri: String = "mongodb://localhost:27017",
                     db: String = "darkfleet"): SparkSession =
    SparkSession.builder()
      .config("spark.mongodb.write.connection.uri", s"$uri/$db.alerts")
      .config("spark.mongodb.read.connection.uri", s"$uri/$db.alerts")
      .appName("darkfleet-serving")
      .getOrCreate()

  /** Alerts/vessel stats DataFrame -> Mongo collection (idempotent overwrite). */
  def writeAlerts(df: DataFrame, mode: SaveMode = SaveMode.Append): Unit =
    df.write.mode(mode).format("mongodb").save()

  /** Vessel dossier lookups + geo queries - paste into mongosh for the demo. */
  val DemoQueries: String =
    """// top dark vessels
      |db.alerts.find({kind: "DARK_GAP"}).sort({metric: -1}).limit(10)
      |
      |// everything that happened near a choke point (2dsphere geo query)
      |db.alerts.createIndex({loc: "2dsphere"})
      |db.alerts.find({loc: {$near: {
      |  $geometry: {type: "Point", coordinates: [11.0, 55.5]},  // Skagen area
      |  $maxDistance: 20000}}})
      |
      |// aggregation pipeline: dark hours per vessel
      |db.alerts.aggregate([
      |  {$match: {kind: "DARK_GAP"}},
      |  {$group: {_id: "$mmsi", darkHours: {$sum: "$metric"}, events: {$sum: 1}}},
      |  {$sort: {darkHours: -1}}, {$limit: 20}])
      |""".stripMargin

  /** Create the geo index once (call after first write). */
  def ensureGeoIndex(uri: String = "mongodb://localhost:27017",
                     db: String = "darkfleet"): Unit = {
    val client = com.mongodb.client.MongoClients.create(uri)
    try client.getDatabase(db).getCollection("alerts")
      .createIndex(Indexes.geo2dsphere("loc"))
    finally client.close()
  }
}
