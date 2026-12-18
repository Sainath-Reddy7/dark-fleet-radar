package dk.darkfleet.core

import dk.darkfleet.{Ais, AisPing}

/**
 * THE flagship detector: a vessel that was underway and then goes silent for
 * more than the threshold is a dark-ship candidate (transponder switched off).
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

/** Vessel barely moving in open water for a long window - rendezvous / STS hint. */
final class LoiteringDetector(radiusKm: Double = 1.0, minMinutes: Double = 120.0)
    extends Detector("LOITERING") {

  override def detect(pings: Seq[AisPing]): Seq[Alert] = {
    val sorted = pings.sortBy(_.ts)
    if (sorted.length < 3) return Nil
    // anchor point = first ping; alert while consecutive pings stay inside radius
    val anchor = sorted.head
    var start = anchor
    var last = anchor
    val out = scala.collection.mutable.ArrayBuffer.empty[Alert]
    for (p <- sorted.tail) {
      val within = Ais.haversineKm(anchor.lat, anchor.lon, p.lat, p.lon) <= radiusKm
      if (within) last = p
      else {
        maybeAlert(start, last, out)
        start = p; last = p
      }
    }
    maybeAlert(start, last, out)
    out.toSeq
  }

  private def maybeAlert(start: AisPing, last: AisPing,
                         out: scala.collection.mutable.ArrayBuffer[Alert]): Unit = {
    val minutes = (last.ts - start.ts) / 60.0
    if (minutes >= minMinutes) out += Alert(
      start.mmsi, name, start.ts, last.ts, minutes,
      f"held position ${minutes}%.0f min within ${radiusKm}%.1f km at " +
        f"(${start.lat}%.4f,${start.lon}%.4f)")
  }
}

/** Computed speed between consecutive pings far above reported SOG - position spoofing hint. */
final class SpeedAnomalyDetector(factor: Double = 3.0, minDeltaKn: Double = 8.0)
    extends Detector("SPEED_ANOMALY") {

  override def detect(pings: Seq[AisPing]): Seq[Alert] = {
    val sorted = pings.sortBy(_.ts)
    (sorted.init zip sorted.tail).flatMap { case (a, b) =>
      val hours = (b.ts - a.ts) / 3600.0
      if (hours <= 0 || a.sog.isNaN) None else {
        val impliedKn = Ais.haversineKm(a.lat, a.lon, b.lat, b.lon) / 1.852 / hours
        val delta = impliedKn - a.sog
        if (delta > minDeltaKn && impliedKn > factor * math.max(1.0, a.sog)) Some(Alert(
          a.mmsi, name, a.ts, b.ts, delta,
          f"implied ${impliedKn}%.1f kn vs reported ${a.sog}%.1f kn"))
        else None
      }
    }
  }
}
