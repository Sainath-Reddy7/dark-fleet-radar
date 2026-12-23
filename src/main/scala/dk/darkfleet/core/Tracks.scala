package dk.darkfleet.core

import dk.darkfleet.AisPing

/** Streams one ship's track at a time out of rows that are already sorted by (mmsi, ts). */
object Tracks {

  /**
   * Input must be sorted by station id, then time. Because the sort is part of
   * the shuffle (`repartitionAndSortWithinPartitions`), one ship's whole track
   * arrives consecutively, so tracks can be cut out of the stream as it is read.
   * Only the current track is ever held in memory, not the rest of the
   * partition: with eight days of data, materialising a whole partition at once
   * exhausted a 4 GB heap.
   *
   * The buffer handed out is not copied and must not be mutated by its reader.
   */
  def fromSorted(sorted: Iterator[AisPing]): Iterator[Seq[AisPing]] = new Iterator[Seq[AisPing]] {
    private var pending: Option[AisPing] = None

    private def pull(): Unit = pending = if (sorted.hasNext) Some(sorted.next()) else None

    pull()

    override def hasNext: Boolean = pending.nonEmpty

    override def next(): Seq[AisPing] = {
      val first = pending.getOrElse(throw new NoSuchElementException("next on empty iterator"))
      pending = None
      val track = scala.collection.mutable.ArrayBuffer.empty[AisPing]
      track += first
      var sameShip = true
      while (sameShip && sorted.hasNext) {
        val p = sorted.next()
        if (p.mmsi == first.mmsi) track += p
        else { pending = Some(p); sameShip = false }
      }
      track
    }
  }
}
