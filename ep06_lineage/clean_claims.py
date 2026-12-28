"""Spark: one night's claims files into one table. spark-submit clean_claims.py <day>"""
import os, sys
from pyspark.sql import SparkSession, functions as F
DAY = sys.argv[1]; LAND, STAGE = os.environ["LANDING"], os.environ["STAGE"]
spark = SparkSession.builder.appName("clean_claims").getOrCreate(); spark.sparkContext.setLogLevel("ERROR")
TYPES = "claim_id string, member_no string, clinic_code string, visit_date date, visit_type string, medicine_code string, quantity int, amount_ksh bigint"
claims = spark.read.schema(TYPES).option("header", True).csv(f"{LAND}/{DAY}", pathGlobFilter="claims_*.csv")
claims.withColumn("visit_type", F.lower(F.trim("visit_type"))).write.mode("overwrite").parquet(f"{STAGE}/claims")
print("rows:", spark.read.parquet(f"{STAGE}/claims").count()); spark.stop()
