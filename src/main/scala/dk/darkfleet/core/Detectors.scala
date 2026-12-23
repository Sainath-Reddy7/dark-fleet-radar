package dk.darkfleet.core

import dk.darkfleet.{Ais, AisPing}

/**
 * THE flagship detector: a vessel that was underway and then goes silent for
 * more than the threshold is a dark-ship candidate (transponder switched off).
 *
 * Known limit: a ship that simply sailed out of receiver coverage looks the
 * same in the data. Alerts are candidates for an analyst, not verdicts.
 */
final class DarkGapDetector(minGapHours: Double = 6.0, minSogBefore: Double = 2.0)
    extends Detector("DARK_GAP") {

  override def detect(pings: Seq[AisPing]): Seq[Alert] = {
    val sorted = pings.sortBy(_.ts)
    (sorted.init zip sorted.tail).flatMap { case (a, b) =>
      val gapH = (b.ts - a.ts) / 3600.0
      val wasUnderway = !a.sog.isNaN && a.sog > minSogBefore
      if (gapH > minGapHours && wasUnderway) Some(Alert(
        mmsi = a.mmsi, kind = name, startTs = a.ts, endTs = b.ts, metric = gapH,
        details = f"silent ${gapH}%.1fh from (${a.lat}%.4f,${a.lon}%.4f) to " +
          f"(${b.lat}%.4f,${b.lon}%.4f), ${Ais.haversineKm(a.lat, a.lon, b.lat, b.lon)}%.0f km apart"
      )) else None
    }
  }
}

/**
 * Ship that holds position in open water for a long time: the shape of a
 * rendezvous.
 *
 * The time-ordered track is cut into maximal segments that stay within
 * `radiusKm` of the segment's first ping. A segment is reported when it lasts
 * `minMinutes`, contains no silence longer than `maxGapMinutes`, is not
 * declared at anchor / moored by the crew, and lies outside every port
 * geofence it was given.
 */
final class LoiteringDetector(radiusKm: Double = 1.0, minMinutes: Double = 120.0,
                              maxGapMinutes: Double = 30.0,
                              portGeofences: Seq[(Double, Double, Double)] = Nil)
    extends Detector("LOITERING") {

  override def detect(pings: Seq[AisPing]): Seq[Alert] = {
    val sorted = pings.sortBy(_.ts)
    val out = scala.collection.mutable.ArrayBuffer.empty[Alert]
    var i = 0
    while (i < sorted.length) {
      val anchor = sorted(i)
      var j = i
      var declaredStationary = Ais.isDeclaredStationary(anchor.navStatus)
      var openSegment = true
      while (openSegment && j + 1 < sorted.length) {
        val next = sorted(j + 1)
        val closeEnough = Ais.haversineKm(anchor.lat, anchor.lon, next.lat, next.lon) <= radiusKm
        val recentEnough = next.ts - sorted(j).ts <= (maxGapMinutes * 60).toLong
        if (closeEnough && recentEnough) {
          j += 1
          declaredStationary |= Ais.isDeclaredStationary(next.navStatus)
        } else openSegment = false
      }
      val minutes = (sorted(j).ts - anchor.ts) / 60.0
      if (minutes >= minMinutes && !declaredStationary && farFromPorts(anchor))
        out += Alert(anchor.mmsi, name, anchor.ts, sorted(j).ts, minutes,
          f"held position ${minutes}%.0f min within $radiusKm km at " +
            f"(${anchor.lat}%.4f,${anchor.lon}%.4f)")
      i = j + 1
    }
    out.toSeq
  }

  /** Geofences are (lat, lon, radius_km); `PortMarginKm` is added to each radius. */
  private def farFromPorts(p: AisPing): Boolean =
    portGeofences.forall { case (lat, lon, radius) =>
      Ais.haversineKm(p.lat, p.lon, lat, lon) > radius + LoiteringDetector.PortMarginKm
    }
}

object LoiteringDetector {
  val PortMarginKm = 5.0
}

/**
 * Position jump between consecutive reports that the ship's own reported
 * speed cannot explain: a spoofing hint, two units sharing one MMSI, or a
 * faulty GPS feed.
 *
 * Two guards matter on real data. (1) Distance: a ship's reported position
 * wobbles by tens of metres from one report to the next, which over a
 * one-second gap looks like 150+ knots - GPS wobble is metres, a real jump
 * is kilometres. (2) The reference speed is the higher of the two reports:
 * a ship that moves normally for an hour with a stale "0.0 kn" field is not
 * jumping, its speed field just was not updated.
 */
final class SpeedAnomalyDetector(factor: Double = 3.0, minDeltaKn: Double = 8.0,
                                 minExcessKm: Double = 1.0)
    extends Detector("SPEED_ANOMALY") {

  override def detect(pings: Seq[AisPing]): Seq[Alert] = {
    val sorted = pings.sortBy(_.ts)
    (sorted.init zip sorted.tail).flatMap { case (a, b) =>
      val hours = (b.ts - a.ts) / 3600.0
      val speeds = Seq(a.sog, b.sog).filterNot(_.isNaN)
      if (hours <= 0 || speeds.isEmpty) None else {
        val refKn = speeds.max
        val stepKm = Ais.haversineKm(a.lat, a.lon, b.lat, b.lon)
        val impliedKn = stepKm / 1.852 / hours
        val delta = impliedKn - refKn
        val excessKm = stepKm - refKn * 1.852 * hours
        val reported = if (speeds.min == speeds.max) f"${refKn}%.1f"
                       else f"${speeds.min}%.1f-${refKn}%.1f"
        if (delta > minDeltaKn && impliedKn > factor * math.max(1.0, refKn)
            && excessKm >= minExcessKm)
          Some(Alert(a.mmsi, name, a.ts, b.ts, delta,
            f"jumped $stepKm%.2f km in ${b.ts - a.ts} s: " +
              f"implied $impliedKn%.1f kn vs reported $reported kn"))
        else None
      }
    }
  }
}
