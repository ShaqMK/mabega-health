# spark-submit, with OpenLineage listening. The parent lines tie Spark's run to the Airflow task that started it.
exec "$SPARK_HOME/bin/spark-submit" --master 'local[2]' --driver-memory 1g --jars "$OPENLINEAGE_JAR" \
  --conf spark.extraListeners=io.openlineage.spark.agent.OpenLineageSparkListener \
  --conf spark.openlineage.transport.type=http --conf spark.openlineage.transport.url="$OPENLINEAGE_URL" --conf spark.openlineage.namespace=mabega \
  --conf spark.openlineage.parentJobNamespace="$PARENT_NAMESPACE" --conf spark.openlineage.parentJobName="$PARENT_JOB" --conf spark.openlineage.parentRunId="$PARENT_RUN" "$@"
