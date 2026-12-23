// Dark Fleet Radar - Big Data Analytics (22AIE312) course project
// Spark 3.5 / Scala 2.12 + one classic Hadoop MapReduce job (Java) for Unit 1.

ThisBuild / scalaVersion := "2.12.19"
ThisBuild / organization := "dk.darkfleet"
ThisBuild / version := "0.1.0-SNAPSHOT"

name := "dark-fleet-radar"

// NOTE: dependencies are "compile" scope so `sbt run` works standalone for development.
// For spark-submit on the course Docker cluster you may switch these to "provided".
lazy val sparkDeps = Seq(
  "org.apache.spark" %% "spark-core"       % "3.5.1",
  "org.apache.spark" %% "spark-sql"        % "3.5.1",
  "org.apache.spark" %% "spark-mllib"      % "3.5.1",
  "org.apache.spark" %% "spark-streaming"  % "3.5.1",
  // GraphX ships inside spark-core for Scala 2.12 (org.apache.spark.graphx package)
  "org.mongodb.spark" %% "mongo-spark-connector" % "10.3.0",
  // Classic Hadoop MapReduce (Unit 1) - the Java job in src/main/java
  "org.apache.hadoop" % "hadoop-client"    % "3.3.6"
)

lazy val root = (project in file("."))
  .settings(
    libraryDependencies := sparkDeps,
    Compile / mainClass := Some("dk.darkfleet.App"),
    // Heap of the forked run. Override with DFR_HEAP=6g for multi-day runs.
    javaOptions ++= Seq(
      s"-Xmx${sys.env.getOrElse("DFR_HEAP", "4g")}",
      // Spark 3.5 on Java 17+/21 needs these module opens
      "--add-opens=java.base/sun.nio.ch=ALL-UNNAMED",
      "--add-opens=java.base/java.lang=ALL-UNNAMED",
      "--add-opens=java.base/java.lang.invoke=ALL-UNNAMED",
      "--add-opens=java.base/java.util=ALL-UNNAMED",
      "--add-opens=java.base/java.net=ALL-UNNAMED",
      // lets Spark's serialization debugger report closure errors instead of crashing
      "--add-opens=java.base/sun.security.action=ALL-UNNAMED",
      // Windows local dev: load hadoop.dll from the vendored winutils
      "-Djava.library.path=tools/vendor/hadoop/bin",
    ),
    fork := true
  )
