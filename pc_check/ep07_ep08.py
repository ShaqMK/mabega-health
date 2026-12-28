"""One command for two episodes: runs Episode 7's demo, keeps its findings, removes it, then runs Episode 8's.   python pc_check/ep07_ep08.py
   About 35 minutes, plus the downloads the first time. Run it after 09:00. One log on your Desktop: mabega-ep07-ep08.log"""
import os, subprocess, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / "ep08_alerts")); sys.dont_write_bytecode = True; import run
tmp = tempfile.mkdtemp(); logs = []; env = {**os.environ, "PYTHONUTF8": "1"}
a = subprocess.run([sys.executable, str(R / "ep07_watch" / "run.py")], env=env).returncode; logs.append(run.LOG.with_name("mabega-ep07.log"))
subprocess.run(["docker", "compose", "--project-directory", str(R / "ep07_watch"), "-f", str(R / "ep07_watch" / "docker-compose.yml"), "cp", "bench:/work/data/findings", tmp], capture_output=True)
subprocess.run([sys.executable, str(R / "ep07_watch" / "run.py"), "--clean"], env=env)
f = os.path.join(tmp, "findings"); f = f if os.path.exists(os.path.join(f, "ep05.json")) else ""
b = subprocess.run([sys.executable, str(R / "ep08_alerts" / "run.py")], env={**env, "MABEGA_FINDINGS": f}).returncode; logs.append(run.LOG)
both = run.LOG.with_name("mabega-ep07-ep08.log"); both.write_text("\n\n".join(f"######## {p.name}\n" + (p.read_text(encoding="utf-8") if p.exists() else "no log") for p in logs), encoding="utf-8")
print(f"\nEpisode 7: {'worked' if not a else 'FAILED'}. Episode 8: {'worked' if not b else 'FAILED'}.\nPlease send back one file: {both}\nand a screenshot of http://localhost:3060/d/health\nFinished with it? python ep08_alerts/run.py --clean")
