"""One night at Mabega Health, watched. It checks the files that had come by 06:00, loads them, builds the reports,
and sends three things to the Collector while it works: metrics, logs and a trace.     python ep07_watch/watch.py 2026-11-19"""
import csv, datetime as dt, importlib.util, logging, os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [f"{ROOT}/{p}" for p in ("ep03_door", "ep04_contract", "ep05_compare", "pipeline", "scoreboard")]
def module(name, path): s = importlib.util.spec_from_file_location(name, f"{ROOT}/{path}"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
ep02, ep04 = module("ep02", "ep02_tests/run.py"), module("ep04", "ep04_contract/run.py"); logging.disable(logging.NOTSET)
import compare, door, load_plain, rules
from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.logging.handler import LoggingHandler
from opentelemetry.sdk._logs import LoggerProvider
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

def connect():
    """Three senders, one address: OTEL_EXPORTER_OTLP_ENDPOINT, the Collector."""
    who = Resource.create({"service.name": "mabega-nightly", "service.instance.id": "nightly"}); t = TracerProvider(resource=who); t.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    m = MeterProvider(resource=who, metric_readers=[PeriodicExportingMetricReader(OTLPMetricExporter())]); l = LoggerProvider(resource=who); l.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
    log = logging.getLogger("night"); log.setLevel(logging.INFO); log.propagate = False; log.addHandler(LoggingHandler(logger_provider=l)); return t, m, l, log

def epoch(s): return dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone(dt.timedelta(hours=3))).timestamp()      # Nairobi time

def night(day, t, m, log):
    tr, me = t.get_tracer("night"), m.get_meter("night"); folder = f"{load_plain.DATA}/landing/{day}"; six = f"{dt.date.fromisoformat(day) + dt.timedelta(days=1)} 06:00"
    landed, rows = me.create_gauge("mabega.file.landed", unit="s", description="when the newest file from a clinic landed"), me.create_gauge("mabega.file.rows")
    due, came, refused, aside = me.create_gauge("mabega.files.due"), me.create_gauge("mabega.files.arrived"), me.create_gauge("mabega.files.refused"), me.create_gauge("mabega.file.set_aside")
    ok, took = me.create_gauge("mabega.night.last_success", unit="s"), me.create_gauge("mabega.night.duration", unit="s"); start = time.time()
    with tr.start_as_current_span("night", attributes={"day": day}) as root:
        with tr.start_as_current_span("look for files"):
            here = {a["file"]: a["arrived_at"] for a in csv.DictReader(open(f"{folder}/_arrivals.csv")) if a["arrived_at"] <= six}
            due.set(len(compare.CLINICS)); files = [f"claims_{c}.csv" for c in compare.CLINICS]; came.set(sum(f in here for f in files))
            for c, f in zip(compare.CLINICS, files):
                if f in here: landed.set(epoch(here[f]), {"clinic": c})
                else: log.warning("nothing from %s by 06:00", c, extra={"clinic": c})
        D = door.Door(); cp = D.suite("rows", rules.row_rules()); n = 0
        for f in sorted(x for x in here if x.startswith("claims")):
            c = f[7:10]
            with tr.start_as_current_span("check file", attributes={"file": f}) as s:
                df = door.read(f"{folder}/{f}"); rows.set(len(df), {"clinic": c})
                with tr.start_as_current_span("the door (GX)"): bad = [door.label(r) for r in D.run(cp, df).results if not r.success] if "amount_ksh" in df else ["columns"]
                with tr.start_as_current_span("the contract"): bad += [x for x, _ in ep04.check(f"{folder}/{f}")[0]]
                aside.set(int(bool(bad)), {"clinic": c, "reason": bad[0] if bad else "none"})
                if bad: n += 1; s.set_status(trace.StatusCode.ERROR, bad[0]); log.error("%s set aside: %s", f, bad[0], extra={"file": f})
                else: log.info("%s ok, %d rows", f, len(df), extra={"file": f})
        refused.set(n)
        with tr.start_as_current_span("load the warehouse"): db = f"{ep02.TMP}/watch.duckdb"; con = load_plain.load(f"{load_plain.DATA}/landing", day[:7], db)[0]; con.close()
        with tr.start_as_current_span("build the reports (dbt)"): last = (dt.date.fromisoformat(day[:7] + "-28") + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1); ep02.dbt(db, "build", severity="warn", first_day=day[:7] + "-01", last_day=str(last))
        ok.set(time.time()); took.set(time.time() - start); log.info("night finished"); return format(root.get_span_context().trace_id, "032x")

if __name__ == "__main__":
    t, m, l, log = connect(); print("trace", night(sys.argv[1], t, m, log)); [p.shutdown() for p in (t, m, l)]
