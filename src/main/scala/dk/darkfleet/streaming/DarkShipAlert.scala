package dk.darkfleet.streaming

import dk.darkfleet.{Ais, AisPing}
import org.apache.spark.SparkConf
import org.apache.spark.streaming.{Seconds, StreamingContext}

/**
 * Unit 4 stream processing: the live dark-ship alarm (the demo's climax).
 *
 * The replay server (scripts/replay_server.py) re-broadcasts a real day of
 * AIS over a socket; this job keeps STATE per vessel ("last seen"), and when a
 * vessel that was underway stops reporting for > silenceMinutes, it fires a
 * DARK_GAP alert to the console (and optionally MongoDB via MongoDossier).
 *
 * Syllabus checkboxes: DStreams, micro-batching, stateful transformation
 * (updateStateByKey), windowed counts, checkpointing.
 *
 * usage: sbt "runMain dk.darkfleet.streaming.DarkShipAlert localhost 9999 10"
 */
object DarkShipAlert {

  def main(args: Array[String]): Unit = {
    val host       = if (args.length > 0) args(0) else "localhost"
    val port       = if (args.length > 1) args(1).toInt else 9999
    val batchSecs  = if (args.length > 2) args(2).toInt else 10
    val silenceMin = if (args.length > 3) args(3).toInt else 30
    val minSog     = 2.0   // vessel must have been underway to count as "went dark"

    val conf = new SparkConf().setMaster("local[2]").setAppName("darkfleet-alert")
    val ssc = new StreamingContext(conf, Seconds(batchSecs))
    ssc.checkpoint("checkpoint/darkship")          // checkpointing (Unit 4)

    val stream = ssc.socketTextStream(host, port)

    // parse + keep only valid underway pings
    val pings = stream.flatMap(Ais.parse).filter(p => !p.sog.isNaN && p.sog > minSog)

    // STATEFUL: track last-seen ping per vessel across batches
    val lastSeen = pings.map(p => (p.mmsi, p)).updateStateByKey { (news, prev: Option[AisPing]) =>
      news.lastOption.orElse(prev)
    }

    // join with a windowed "who is currently visible" set to find silent vessels
    val nowSec = System.currentTimeMillis() / 1000
    val active = pings.window(Seconds(batchSecs * 6)).map(p => p.mmsi)
      .transform(_.distinct())
      .map(id => (id, true))

    val silent = lastSeen.cogroup(active)
      .filter { case (mmsi, (lasts, actives)) =>
        actives.isEmpty && lasts.nonEmpty &&
          (nowSec - lasts.head.ts) > silenceMin * 60
      }

    silent.foreachRDD { rdd =>
      rdd.collect().foreach { case (mmsi, (lasts, _)) =>
        val p = lasts.head
        println(f"[DARK SHIP] mmsi=$mmsi silent since ${p.ts} " +
          f"last position (${p.lat}%.4f, ${p.lon}%.4f) sog=${p.sog}%.1f kn")
        // TODO: also persist via MongoDossier.writeAlerts when Mongo is up
      }
    }

    ssc.start()
    ssc.awaitTermination()
  }
}
