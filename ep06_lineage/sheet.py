"""Kilonzo copies the finance report into a spreadsheet by hand. No tool sees that, so we tell the map ourselves."""
import datetime as dt, os
from openlineage.client import OpenLineageClient
from openlineage.client.event_v2 import InputDataset, Job, OutputDataset, Run, RunEvent, RunState
from openlineage.client.uuid import generate_new_uuid
db = os.environ["MABEGA_DB"]; run = Run(str(generate_new_uuid())); client = OpenLineageClient()
for state in (RunState.START, RunState.COMPLETE):
    client.emit(RunEvent(eventType=state, eventTime=dt.datetime.now(dt.timezone.utc).isoformat(), run=run,
        job=Job("mabega", "kilonzo_copies_by_hand"), producer="https://example.com/mabega",
        inputs=[InputDataset(f"duckdb://{db}", "mabega.main.finance_report")],
        outputs=[OutputDataset("spreadsheets", "board_summary")]))
