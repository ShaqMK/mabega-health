"""What happens when a claim number becomes a label? One night's claims, each with its own line.   python labels.py"""
import csv, glob, os, sys, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import history
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
m = MeterProvider(resource=Resource.create({"service.name": "labels", "service.instance.id": "1"}), metric_readers=[PeriodicExportingMetricReader(OTLPMetricExporter())])
a, b = m.get_meter("x").create_gauge("labels.by_clinic"), m.get_meter("x").create_gauge("labels.by_claim"); n = 0
for f in glob.glob(f"{history.DATA}/clean/2026-11-19/claims_*.csv"):
    for r in csv.DictReader(open(f)): n += 1; a.set(int(r["amount_ksh"]), {"clinic": r["clinic_code"]}); b.set(int(r["amount_ksh"]), {"claim": r["claim_id"]})
m.shutdown(); print("claims that night:", n)
