# mabega-health

Sample data and demos for **Data Engineering, Sketched: Data Quality** (Season 9).

Mabega Health is a fictional Kenyan health insurer. All of its data is generated with a fixed seed: no real members, clinics, claims or prices. Members are numbers only, with no names, ID numbers, phone numbers or diagnoses.

## What you need

- Python 3.10 or newer, and about 1.5 GB of free disk space
- Docker from Episode 6, and no cloud account at all

## Set up

```bash
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python scripts/generate.py           # two months of files, about 26 MB
```

## The 20 planted errors

`planted_errors.yaml` lists them: what, where, which day, and how a person would notice. `scripts/plant.py` plants them, and `scoreboard/` counts how many were found. **No check may read that file.** Rules come from clean October data and from what the clinics agreed.

## The episodes

| Episode | Run | What it shows |
|---|---|---|
| 0 | `python ep00_big_map/demo.py` | Every number in "The big map": the starting score, and one small example of each tool |
| 1 | `python ep01_quiet/one_at_a_time.py` then `python ep01_quiet/look_first.py` | What each mistake does to the report by itself, and what ten minutes of looking shows |
| 2 | `python ep02_tests/run.py` | The same dbt tests three ways: stop, warn, and a quarantine with an owner |
| 3 | `python ep03_door/run.py` (about 5 minutes, or `--quick`) | GX Core on every file as it arrives, then the load and the tests |
| 4 | `python ep04_contract/run.py` (about 5 minutes, or `--quick`) | The contract on every file, and what its check says about changes |
| 5 | `python ep05_compare/compare.py` | What came against what each clinic sent, limits for unusual counts, and the report once the files are sent again |
| 6 | `python ep06_lineage/run.py` (Docker, about 10 minutes, plus about 2 GB of downloads the first time) | One night through Airflow, Spark and dbt, drawn by Marquez, and which reports a wrong feed reaches |
| 7 | `python ep07_watch/run.py` (Docker, about 10 minutes, plus downloads) | Three nights sending metrics, logs and traces, and which alarm rule notices a missing file |
| 8 | `python ep08_alerts/run.py` (Docker, about 20 minutes, plus downloads) | November's alarms through Alertmanager four ways, a runbook for each alarm, and Kilonzo's health page in Grafana |
| 9 | `python ep09_finale/december.py`, `first_run.py`, `second_run.py`, `misses.py` (all in `ep09_finale`, about 10 minutes, no Docker) | A new month, the frozen checks, and one bad morning. `incident.md` is the write-up. The first run uses the loader from before the repair (`load_before.py`), so you can see it fall over |

Run Episodes 2, 3 and 4 before 5. Each one keeps its findings in `data/findings/`, and the next adds to them.

## Where things are

| Folder | What |
|---|---|
| `data/landing/<day>/` | The files as they arrived. November has the errors |
| `data/clean/<day>/` | The files as they should be. Only the scoreboard and the demos' "really" lines may read November's |
| `pipeline/` | The load as it is at the start, with no checks. Each row remembers its file |
| `pc_check/` | A short Docker check of dbt version 2 and Marquez, used while making the series |
| `scoreboard/` | Counts what was found, and the false alarms |
| `dbt/` | The tables and reports |
| `contracts/` | What a clinic's claims file must look like |

Every version is pinned in `requirements.txt`. The measured results are in `MEASUREMENTS.md`.
