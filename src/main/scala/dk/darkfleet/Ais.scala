package dk.darkfleet

import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

/** A single clean AIS position report (post-ingestion canonical format). */
final case class AisPing(
    ts: Long,        // epoch seconds
    mmsi: Long,      // vessel id
    lat: Double,
    lon: Double,
    sog: Double,     // speed over ground, knots
    cog: Double,     // course over ground
    heading: Double,
    navStatus: String,
    mobileType: String,
    shipType: String,
    name: String,
    imo: String,
    draught: Double,
    destination: String
)

/**
 * Parser for raw DMA AIS CSV lines (Danish locale).
 *
 * Handles the real-world quirks that make this dataset "dirty" (a course
 * feature, not a bug): ';' vs ',' delimiters, decimal commas ("57,8794"),
 * dd/MM/yyyy timestamps, empty numeric fields, junk characters in MMSI.
 */
object Ais {
  private val DmaTs: DateTimeFormatter =
    DateTimeFormatter.ofPattern("d/M/y H:m:s").withLocale(Locale.US)
  private val IsoTs: DateTimeFormatter =
    DateTimeFormatter.ISO_LOCAL_DATE_TIME

  /** Parse a raw CSV line to an AisPing; None when malformed. */
  def parse(line: String): Option[AisPing] = {
    val delim = if (line.indexOf(';') >= 0) ';' else ','
    val f = line.split(delim).map(_.trim)
    if (f.length < 9) return None
    try {
      val ts = parseTs(f(0)).getOrElse(return None)
      val mmsi = toLong(f(2)).getOrElse(return None)
      val lat = toDouble(f(3)).getOrElse(return None)
      val lon = toDouble(f(4)).getOrElse(return None)
      if (mmsi <= 0 || lat < -90 || lat > 90 || lon < -180 || lon > 180) return None
      Some(AisPing(
        ts = ts, mmsi = mmsi, lat = lat, lon = lon,
        sog = toDouble(f(7)).getOrElse(Double.NaN),
        cog = toDouble(f(8)).getOrElse(Double.NaN),
        heading = toDouble(f(9)).getOrElse(Double.NaN),
        navStatus = f(5), mobileType = f(1),
        shipType = field(f, 13), name = field(f, 12),
        imo = field(f, 10),
        draught = field(f, 18).flatMap(toDouble).getOrElse(Double.NaN),
        destination = field(f, 19)))
    } catch { case _: Exception => None }
  }

  /** Parse the clean canonical CSV produced by the MapReduce job: mmsi,ts,lat,lon,sog */
  def parseClean(line: String): Option[AisPing] = {
    val f = line.split(',').map(_.trim)
    if (f.length < 5) return None
    try Some(AisPing(
      ts = f(1).toLong, mmsi = f(0).toLong,
      lat = f(2).toDouble, lon = f(3).toDouble,
      sog = if (f(4).isEmpty) Double.NaN else f(4).toDouble,
      cog = Double.NaN, heading = Double.NaN,
      navStatus = "", mobileType = "", shipType = "", name = "", imo = "",
      draught = Double.NaN, destination = ""))
    catch { case _: Exception => None }
  }

  private def parseTs(s: String): Option[Long] = {
    try Some(LocalDateTime.parse(s, DmaTs).toEpochSecond(java.time.ZoneOffset.UTC))
    catch {
      case _: Exception =>
        try Some(LocalDateTime.parse(s, IsoTs).toEpochSecond(java.time.ZoneOffset.UTC))
        catch { case _: Exception => None }
    }
  }

  private def toDouble(s: String): Option[Double] =
    if (s == null || s.isEmpty) None
    else try Some(s.replace(',', '.').toDouble) catch { case _: Exception => None }

  private def toLong(s: String): Option[Long] =
    if (s == null || s.isEmpty) None
    else try Some(s.replaceAll("\\D", "").toLong) catch { case _: Exception => None }

  private def field(f: Array[String], i: Int): String = if (i < f.length) f(i) else ""

  /** Great-circle distance in km - the workhorse for track/loitering analytics. */
  def haversineKm(lat1: Double, lon1: Double, lat2: Double, lon2: Double): Double = {
    val R = 6371.0
    val dLat = math.toRadians(lat2 - lat1)
    val dLon = math.toRadians(lon2 - lon1)
    val a = math.sin(dLat / 2) * math.sin(dLat / 2) +
      math.cos(math.toRadians(lat1)) * math.cos(math.toRadians(lat2)) *
      math.sin(dLon / 2) * math.sin(dLon / 2)
    2 * R * math.asin(math.min(1.0, math.sqrt(a)))
  }
}
