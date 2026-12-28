# Airflow, dbt and Spark, each in its own Python environment, in one container. Only for this demo
FROM python:3.12-slim-trixie
RUN apt-get update -qq && apt-get install -qq -y --no-install-recommends openjdk-21-jre-headless procps curl > /dev/null && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL -o /opt/openlineage-spark.jar https://repo1.maven.org/maven2/io/openlineage/openlineage-spark_2.13/1.56.0/openlineage-spark_2.13-1.56.0.jar
RUN python -m venv /opt/airflow && /opt/airflow/bin/pip install -q --no-cache-dir apache-airflow==3.4.1 apache-airflow-providers-openlineage==2.21.2 apache-airflow-providers-standard --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.12.txt && /opt/airflow/bin/pip install -q --no-cache-dir duckdb==1.5.6
RUN python -m venv /opt/dbt && /opt/dbt/bin/pip install -q --no-cache-dir dbt-core==1.12.8 dbt-duckdb==1.12.0 openlineage-dbt==1.56.0 duckdb==1.5.6 pyyaml
RUN python -m venv /opt/spark && /opt/spark/bin/pip install -q --no-cache-dir pyspark==4.1.4
ENV AIRFLOW_BIN=/opt/airflow/bin DBT_BIN=/opt/dbt/bin SPARK_HOME=/opt/spark/lib/python3.12/site-packages/pyspark PYSPARK_PYTHON=/opt/spark/bin/python OPENLINEAGE_JAR=/opt/openlineage-spark.jar
ENV EP06=/repo/ep06_lineage MABEGA_DATA=/work/data LANDING=/work/data/landing STAGE=/work/stage MABEGA_DB=/work/warehouse/mabega.duckdb
ENV AIRFLOW_HOME=/work/airflow AIRFLOW__CORE__DAGS_FOLDER=/repo/ep06_lineage/dags AIRFLOW__CORE__LOAD_EXAMPLES=False AIRFLOW__OPENLINEAGE__NAMESPACE=mabega
ENV OPENLINEAGE_NAMESPACE=mabega OPENLINEAGE_URL=http://marquez:5000 AIRFLOW__OPENLINEAGE__TRANSPORT='{"type": "http", "url": "http://marquez:5000"}'
ENV DBT_SEND_ANONYMOUS_USAGE_STATS=false PYTHONDONTWRITEBYTECODE=1
CMD ["sleep", "infinity"]
