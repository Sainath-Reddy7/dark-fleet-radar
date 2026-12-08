package dk.darkfleet.core

import dk.darkfleet.AisPing

/**
 * Unit 2 artifact: the detector class hierarchy.
 *
 * abstract class Detector + trait Scoreable + concrete overriding subclasses
 * covers the Scala OOP syllabus topics (abstract classes, traits, overriding),
 * and every detector is Serializable so instances ship to Spark executors.
 */
trait Scoreable { def score: Double }

/** One detected anomaly on one vessel. */
final case class Alert(
    mmsi: Long,
    kind: String,
    startTs: Long,
    endTs: Long,
    metric: Double,      // gap hours / loiter minutes / speed delta - detector specific
    details: String
) extends Scoreable {
  /** Normalised 0..1 severity used for ranking and the ML label. */
  override def score: Double = math.min(1.0, metric / severityScale)
  private def severityScale: Double = kind match {
    case "DARK_GAP"     => 48.0   // 48h silent == max severity
    case "LOITERING"    => 720.0  // 12h loitering == max severity
    case "SPEED_ANOMALY" => 15.0  // 15 kn discrepancy == max severity
    case _ => 1.0
  }
}

/**
 * A detector turns the time-ordered pings of ONE vessel into zero or more
 * alerts. Subclasses override detect(); all of them stay serializable.
 */
abstract class Detector(val name: String) extends Serializable {
  /** pings must be sorted by ts ascending. */
  def detect(pings: Seq[AisPing]): Seq[Alert]

  /** Convenience for RDD use: detect over grouped (mmsi, pings). */
  def detectGrouped(grouped: (Long, Iterable[AisPing])): Seq[Alert] =
    detect(grouped._2.toSeq.sortBy(_.ts))
}
