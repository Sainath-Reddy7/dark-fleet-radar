package dk.darkfleet

import java.time.LocalDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

/** A single AIS position report. */
final case class AisPing(
    ts: Long,        // epoch seconds
    mmsi: Long,      // station id: 9 digits for ships, shorter for base stations / AtoN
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
 * Parser for raw DMA AIS CSV lines.
 *
 * Handles the real-world quirks of this archive: ';' vs ',' delimiters (older
 * files are Danish-locale, the 2025 files are international), decimal commas,
 * dd/MM/yyyy HH:mm:ss timestamps, and AIS "not available" defaults such as
 * latitude 91 for a message that carries no position fix.
 */
object Ais {
  private val DmaTs: DateTimeFormatter =
    DateTimeFormatter.ofPattern("d/M/y H:m:s").withLocale(Locale.US)
  private val IsoTs: DateTimeFormatter =
    DateTimeFormatter.ISO_LOCAL_DATE_TIME

  /** Column layout of the canonical table written by the cleaning stage. */
  val CanonicalHeader = "mmsi,ts,lat,lon,sog,nav_status,mobile_type"

  def toCanonical(p: AisPing): String =
    Seq(p.mmsi.toString, p.ts.toString, p.lat.toString, p.lon.toString,
      if (p.sog.isNaN) "" else f"${p.sog}%.3f",
      p.navStatus.replace(',', ' '), p.mobileType.replace(',', ' ')).mkString(",")

  /** Parse a raw CSV line to an AisPing; None when the row has no usable position. */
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
        draught = toDouble(field(f, 18)).getOrElse(Double.NaN),
        destination = field(f, 19)))
    } catch { case _: Exception => None }
  }

  /** Parse a row of the canonical table (see CanonicalHeader). */
  def parseClean(line: String): Option[AisPing] = {
    val f = line.split(",", -1).map(_.trim)
    if (f.length < 5) return None
    try Some(AisPing(
      ts = f(1).toLong, mmsi = f(0).toLong,
      lat = f(2).toDouble, lon = f(3).toDouble,
      sog = if (f(4).isEmpty) Double.NaN else f(4).toDouble,
      cog = Double.NaN, heading = Double.NaN,
      navStatus = field(f, 5), mobileType = field(f, 6),
      shipType = "", name = "", imo = "",
      draught = Double.NaN, destination = ""))
    catch { case _: Exception => None }
  }

  /** True when the crew has told AIS the ship is deliberately not moving. */
  def isDeclaredStationary(navStatus: String): Boolean =
    navStatus.trim.toLowerCase match {
      case "at anchor" | "moored" | "aground" => true
      case _ => false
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

  /** MMSI must be all digits; a value with stray characters is not trusted. */
  private def toLong(s: String): Option[Long] =
    if (s == null || s.isEmpty || !s.forall(_.isDigit)) None
    else try Some(s.toLong) catch { case _: Exception => None }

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
