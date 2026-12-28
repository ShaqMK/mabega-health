"""Airflow: one night at Mabega Health. Spark cleans the files, Python loads the warehouse, dbt builds the reports."""
import os, sys
from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.python import PythonOperator
from openlineage.client.event_v2 import Dataset
sys.path.insert(0, os.environ["EP06"]); import load
DAY, STAGE, DB = os.environ.get("DAY", "2026-11-16"), os.environ["STAGE"], os.environ["MABEGA_DB"]
staged = Dataset("file", f"{STAGE}/claims")                              # Spark's name for what it wrote
warehouse = Dataset(f"duckdb://{DB}", f"{os.path.basename(DB).split('.')[0]}.main.claims")      # dbt's name for what it reads
declared = dict(inlets=[staged], outlets=[warehouse]) if os.environ.get("DECLARE", "yes") == "yes" else {}
parent = "{{ macros.OpenLineageProviderPlugin.lineage_%s(task_instance) }}"
with DAG("mabega_nightly", schedule=None) as dag:
    clean = BashOperator(task_id="clean_claims", append_env=True, bash_command=f"bash $EP06/spark.sh $EP06/clean_claims.py {DAY}", env={"PARENT_NAMESPACE": "{{ macros.OpenLineageProviderPlugin.lineage_job_namespace() }}", "PARENT_JOB": parent % "job_name", "PARENT_RUN": parent % "run_id"})
    load_task = PythonOperator(task_id="load_warehouse", python_callable=load.night, op_args=[DAY], **declared)
    reports = BashOperator(task_id="dbt_reports", append_env=True, bash_command="cd $EP06/dbt && PATH=$DBT_BIN:$PATH dbt-ol build --profiles-dir . --target-path /tmp/dbt-target --log-path /tmp/dbt-logs", env={"OPENLINEAGE_PARENT_ID": parent % "parent_id"})
    clean >> load_task >> reports
