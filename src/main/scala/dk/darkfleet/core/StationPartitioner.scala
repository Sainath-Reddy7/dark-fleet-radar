package dk.darkfleet.core

import org.apache.spark.Partitioner

/**
 * Partitions by station id and nothing else, so every ping of one station
 * lands in one partition however the records are then sorted.
 *
 * Spark's HashPartitioner hashes the whole key. On a (mmsi, timestamp) key
 * that scatters one ship's pings across partitions by time, cutting the
 * track into pieces - and every break looks like a ship going silent. The
 * MapReduce job has its VesselPartitioner for the same reason.
 */
final class StationPartitioner(partitions: Int) extends Partitioner {
  override def numPartitions: Int = partitions

  override def getPartition(key: Any): Int = {
    val stationHash = key match {
      case (mmsi: Long, _) => mmsi.hashCode
      case mmsi: Long      => mmsi.hashCode
      case other           => other.hashCode
    }
    java.lang.Math.floorMod(stationHash, partitions)
  }
}
