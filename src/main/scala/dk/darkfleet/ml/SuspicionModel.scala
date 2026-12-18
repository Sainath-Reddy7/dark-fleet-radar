package dk.darkfleet.ml

import org.apache.spark.ml.Pipeline
import org.apache.spark.ml.classification.{LogisticRegression, LinearSVC}
import org.apache.spark.ml.evaluation.BinaryClassificationEvaluator
import org.apache.spark.ml.feature.VectorAssembler
import org.apache.spark.sql.DataFrame
import org.apache.spark.sql.functions.col

/**
 * Unit 3 MLlib: suspicious-vessel classification.
 *
 * The syllabus names bi-class SVM and Logistic Regression - we train BOTH and
 * compare (course requirement: baseline + proper metrics, and "not only
 * accuracy" for imbalanced data, so we report precision/recall/AUC from the
 * suspicious-vs-normal vessel split).
 *
 * Labels: a vessel is suspicious (1) if it has >= minDarkEvents deterministic
 * dark-gap/loitering events; the model then learns from subtler features.
 */
object SuspicionModel {

  def features(vessels: DataFrame): DataFrame = {
    // expected columns: mmsi, gap_count, dark_hours, loiter_minutes, mean_kn,
    //                   night_fraction, implied_speed_violations, label
    val assembler = new VectorAssembler()
      .setInputCols(Array("gap_count", "dark_hours", "loiter_minutes",
        "mean_kn", "night_fraction", "implied_speed_violations"))
      .setOutputCol("features")
    assembler.transform(vessels).na.fill(0.0)
  }

  /** Train LR + SVM, return (name, auc, precision, recall) rows for the report table. */
  def compare(vessels: DataFrame, seed: Int = 42): Seq[(String, Double, Double, Double)] = {
    val Array(train, test) = features(vessels).randomSplit(Array(0.7, 0.3), seed)

    val lr = new LogisticRegression()
      .setLabelCol("label").setFeaturesCol("features")
      .setWeightCol("classWeight")           // handles class imbalance explicitly
    val svm = new LinearSVC()                 // the syllabus's bi-class SVM
      .setLabelCol("label").setFeaturesCol("features")
      .setWeightCol("classWeight")

    def metrics(name: String, pipe: Pipeline) = {
      val model = pipe.fit(train)
      val pred = model.transform(test)
      val auc = new BinaryClassificationEvaluator()
        .setLabelCol("label").setRawPredictionCol("rawPrediction")
        .evaluate(pred)
      val tp = pred.where(col("label") === 1.0 && col("prediction") === 1.0).count().toDouble
      val fp = pred.where(col("label") === 0.0 && col("prediction") === 1.0).count().toDouble
      val fn = pred.where(col("label") === 1.0 && col("prediction") === 0.0).count().toDouble
      val precision = if (tp + fp > 0) tp / (tp + fp) else 0.0
      val recall = if (tp + fn > 0) tp / (tp + fn) else 0.0
      (name, auc, precision, recall)
    }

    Seq(
      metrics("logistic-regression", new Pipeline().setStages(Array(lr))),
      metrics("linear-svm", new Pipeline().setStages(Array(svm))))
  }
}
