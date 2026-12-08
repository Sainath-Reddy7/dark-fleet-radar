package dk.darkfleet.graph

import org.apache.spark.graphx.{Edge, Graph, VertexId}
import org.apache.spark.rdd.RDD
import org.apache.spark.sql.{DataFrame, SparkSession}

/**
 * Unit 4 graph processing: the port-to-port world trade network (GraphX).
 *
 * Vertices = ports (ids from resources/ports.csv).
 * Edges    = voyages between consecutive port calls of the same vessel.
 *
 *   pageRank()             -> Earth's (well: Baltic's) most critical ports
 *   connectedComponents()  -> island clusters of the trade network
 *   subgraph()             -> restrict to tanker traffic (mapVertices/mapEdges/
 *                             aggregateMessages demos)
 */
object TradeGraph {

  /** Build the trade graph from port-call pairs (mmsi, fromPort, toPort, trips). */
  def build(voyages: DataFrame): Graph[String, Int] = {
    val edges: RDD[Edge[Int]] = voyages.select("from_port_id", "to_port_id", "trips")
      .rdd.map { row =>
        Edge(row.getLong(0), row.getLong(1), row.getInt(2))
      }
    // vertex property = human-readable label, filled by caller via ports table
    val vertices: RDD[(VertexId, String)] =
      voyages.sparkSession.sparkContext.emptyRDD[(VertexId, String)]
    Graph(vertices, edges, defaultValue = "")
  }

  def withPortNames(graph: Graph[String, Int], ports: Seq[(Long, String)]): Graph[String, Int] = {
    val sc = graph.vertices.sparkContext
    val vrdd = sc.parallelize(ports)
    Graph(vrdd.union(graph.vertices.reduceByKey((a, _) => a)), graph.edges, "")
  }

  /** PageRank: which ports does the network depend on most? (headline result) */
  def pageRank(graph: Graph[String, Int], tol: Double = 0.0001, resetProb: Double = 0.15) =
    graph.pageRank(tol, resetProb).vertices // (portId, rank)

  /** Connected components of the trade network. */
  def connectedComponents(graph: Graph[String, Int]) = graph.connectedComponents().vertices

  /** aggregateMessages demo: total trips touching each port. */
  def portTraffic(graph: Graph[String, Int]) =
    graph.aggregateMessages[Int](
      triplet => { triplet.sendToDst(triplet.attr); triplet.sendToSrc(triplet.attr) },
      _ + _)

  /** subgraph demo: only edges with >= minTrips (e.g. the busy-lane backbone). */
  def backbone(graph: Graph[String, Int], minTrips: Int) =
    graph.subgraph(epred = e => e.attr >= minTrips)
}
