"""Writes Kilonzo's page as a file, so that it lives in the repo and can be reviewed.   python make_page.py"""
import json, os
DS = {"type": "prometheus", "uid": "prom"}; G, A, R = "#2E8B57", "#D9A21B", "#C0392B"
q = lambda e, **k: {"datasource": DS, "expr": e, "refId": "A", "instant": True, "range": False, **k}
def panel(i, kind, title, x, y, w, h, target, **k): return {"id": i, "type": kind, "title": title, "datasource": DS, "gridPos": dict(x=x, y=y, w=w, h=h), "targets": [target], **k}
steps = lambda *s: {"mode": "absolute", "steps": [{"color": c, "value": v} for v, c in s]}
answer = [{"type": "value", "options": {"2": {"text": "YES", "color": G}, "1": {"text": "YES, BUT READ BELOW", "color": A}, "0": {"text": "NO", "color": R}}}]
big = {"colorMode": "background", "graphMode": "none", "textMode": "value", "reduceOptions": {"calcs": ["lastNotNull"]}}; plain = {**big, "colorMode": "value"}
P = [panel(1, "stat", "Can I use this morning's finance report?", 0, 0, 24, 6, q("report_state"), options=big, fieldConfig={"defaults": {"mappings": answer, "thresholds": steps((None, R))}, "overrides": []}),
     panel(2, "stat", "Clinics in the report, out of 20", 0, 6, 8, 5, q("report_clinics_complete"), options=plain, fieldConfig={"defaults": {"thresholds": steps((None, R), (18, A), (20, G))}, "overrides": []}),
     panel(3, "stat", "Shillings not in it yet, about", 8, 6, 8, 5, q("report_shillings_missing"), options=plain, fieldConfig={"defaults": {"unit": "locale", "decimals": 0, "thresholds": steps((None, "text"))}, "overrides": []}),
     panel(4, "text", "Who is on it", 16, 6, 8, 5, q("vector(1)"), options={"mode": "markdown", "content": "**Moraa** phones the clinics.\n\n**Wekesa** looks after the system.\n\nThis page is new every morning at 06:00."}),
     panel(5, "table", "Not in the report, and why", 0, 11, 24, 6, q("report_clinic_out", format="table"), transformations=[{"id": "organize", "options": {"excludeByName": {"Time": True, "Value": True, "__name__": True}, "indexByName": {"clinic": 0, "why": 1}, "renameByName": {"clinic": "Clinic", "why": "Why"}}}]),
     panel(6, "state-timeline", "The last 30 mornings", 0, 17, 24, 6, {**q("report_state"), "instant": False, "range": True, "legendFormat": "report"}, options={"showValue": "never", "mergeValues": False, "legend": {"displayMode": "hidden", "showLegend": False}}, fieldConfig={"defaults": {"mappings": answer, "custom": {"fillOpacity": 85}}, "overrides": []})]
page = {"uid": "health", "title": "Can I use the report?", "timezone": "Africa/Nairobi", "editable": False, "schemaVersion": 39, "time": {"from": "2026-11-02T03:00:00.000Z", "to": "2026-12-01T06:00:00.000Z"}, "timepicker": {}, "panels": P, "tags": ["mabega"], "version": 1}
json.dump(page, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "grafana/pages/health.json"), "w"), indent=1); print("written,", len(P), "panels")
