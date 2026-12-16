"""LAB-005 local remediation. Run from the original lab directory."""
import json
from pathlib import Path
import subprocess
import sys
import time
from prepare import target


def change(path, old, new):
    cfg = json.loads(path.read_text(encoding="utf-8-sig"))
    services = [s for s in cfg["services"] if s["name"] == "fault"]
    if len(services) != 1 or services[0]["host"] != "api":
        raise ValueError("Expected a single fault service on host api")
    service = services[0]
    if service["port"] == new:
        return
    if service["port"] != old:
        raise ValueError("Unexpected port. No changes made.")
    service["port"] = new
    tmp = path.with_suffix(".pending")
    with tmp.open("x", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    tmp.replace(path)


def main():
    if sys.argv[1:] not in (["fix"], ["restore"]):
        raise SystemExit("Use fix or restore")
    if Path.cwd().resolve() != target.parent.parent.resolve():
        raise SystemExit("Run from the lab folder")
    fix = sys.argv[1] == "fix"
    cmd = ["docker", "compose", "-p", "alonarg12-lab005", "-f", "compose.yaml"]
    def running(name):
        return subprocess.check_output(cmd + ["ps", "-q", name], text=True).strip()
    before = [running(n) for n in ("api", "edge")]
    if not all(before):
        raise SystemExit("Start LAB-005 first.")
    old, new = (7999, 8000) if fix else (8000, 7999)
    change(target, old, new)
    print(f"Local fault target: api:{new}", flush=True)
    subprocess.run(cmd + ["up", "-d", "--no-deps", "--force-recreate", "--wait", "kong"], check=True)
    if before != [running(n) for n in ("api", "edge")]:
        raise SystemExit("Unexpected API or edge replacement")
    print("API and edge container IDs unchanged.", flush=True)
    time.sleep(5)
    subprocess.run([sys.executable, "verify_recovery.py" if fix else "gateway_tests.py"], check=True)


if __name__ == "__main__":
    main()
