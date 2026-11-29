#!/usr/bin/env python3
"""Local browser interface for running and inspecting the gem5 project."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread, Lock
from urllib.parse import urlparse
import csv, json, os, subprocess, sys

ROOT = Path(__file__).resolve().parent
HOST, PORT = "127.0.0.1", int(os.environ.get("GEM5_APP_PORT", "8765"))
APP_VERSION = "2"
state = {"running": False, "action": "", "log": "Ready"}
last_job = {"mode": "", "cpus": [], "workloads": []}
lock = Lock()


def available_workloads():
    names = set()
    for path in (ROOT / "workloads").iterdir():
        name = path.stem if path.suffix == ".S" else path.name
        if path.is_file() and name.rsplit("_", 1)[-1].isdigit():
            names.add(name)
    return sorted(names)

# The standalone page keeps the dashboard UI readable and easy to evolve.
PAGE = (ROOT / "dashboard.html").read_text()


def worker(action, cpu="TimingSimpleCPU", config=None):
    commands = {
        "run": [sys.executable, str(ROOT / "run_all.py")],
        "train": [sys.executable, str(ROOT / "train_model.py")],
        "plots": [sys.executable, str(ROOT / "make_plots.py")],
    }
    try:
        if action in ("run", "analyze", "compare"):
            selected = (config or {}).get("workloads", [])
            missing = [name for name in selected if not (ROOT / "workloads" / name).is_file()]
            if missing:
                built = subprocess.run([sys.executable, str(ROOT / "build_workloads.py")], cwd=ROOT, capture_output=True, text=True)
                if built.returncode:
                    raise RuntimeError((built.stdout + "\n" + built.stderr).strip() or "Workload build failed")
        if action in ("analyze", "compare"):
            logs = []
            for model in config["cpus"]:
                proc = subprocess.run(commands["run"] + ["--cpu", model, "--workloads", *config["workloads"]], cwd=ROOT, capture_output=True, text=True)
                summaries = [line.strip() for line in proc.stdout.splitlines() if "CPI=" in line]
                logs.append(f"{model}: {'completed' if proc.returncode == 0 else 'failed'}\n" + ("\n".join(summaries) or "No workload summary returned."))
                if proc.returncode:
                    logs.append((proc.stderr or proc.stdout)[-2400:])
                    break
            with lock:
                state["log"] = "\n".join(logs)[-9000:]
                if proc.returncode: state["log"] += f"\nProcess exited with code {proc.returncode}."
                else: last_job.update(mode=action, **config)
            return
        elif action == "run":
            proc = subprocess.run(commands["run"] + ["--cpu", cpu], cwd=ROOT, capture_output=True, text=True)
        else:
            proc = subprocess.run(commands[action], cwd=ROOT, capture_output=True, text=True)
        with lock:
            state["log"] = (proc.stdout + "\n" + proc.stderr).strip()[-9000:] or "Finished."
            if proc.returncode: state["log"] += f"\nProcess exited with code {proc.returncode}."
    except subprocess.CalledProcessError as exc:
        with lock: state["log"] = ((exc.stdout or "") + "\n" + (exc.stderr or "") + "\n" + str(exc)).strip()[-9000:]
    except Exception as exc:
        with lock: state["log"] = str(exc)
    finally:
        with lock: state["running"] = False; state["action"] = ""


class Handler(BaseHTTPRequestHandler):
    def send(self, body, content_type="application/json", status=200):
        if isinstance(body, str): body = body.encode()
        self.send_response(status); self.send_header("Content-Type", content_type); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path = urlparse(self.path)
        if path.path == "/": return self.send(PAGE, "text/html; charset=utf-8")
        if path.path == "/api/health": return self.send(json.dumps({"version": APP_VERSION}))
        if path.path == "/api/data":
            rows = list(csv.DictReader((ROOT / "dataset.csv").open())) if (ROOT / "dataset.csv").exists() else []
            latest = {}
            for row in rows: latest[row["workload"]] = row
            workload_order = {"compute": 0, "memory": 1, "branch": 2}
            workloads = sorted(latest.values(), key=lambda row: (workload_order.get(row["label"].lower(), 9), int(row["workload"].rsplit("_", 1)[-1])))
            by_cpu = {}
            for row in rows:
                model = row.get("cpu_model") or "TimingSimpleCPU"
                by_cpu[(model, row["workload"])] = row
            job_rows = []
            for workload in last_job.get("workloads", []):
                job_rows.append({model: by_cpu.get((model, workload)) for model in last_job.get("cpus", [])} | {"workload": workload})
            job = {"mode": last_job.get("mode", ""), "cpus": last_job.get("cpus", []), "workloads": last_job.get("workloads", []), "rows": job_rows}
            available = available_workloads()
            with lock: snapshot = dict(state)
            return self.send(json.dumps({"rows": rows, "workloads": workloads, "availableWorkloads": available, "job": job, "status": snapshot}))
        if path.path == "/api/predict":
            from urllib.parse import parse_qs
            name = parse_qs(path.query).get("name", [""])[0]
            rows = list(csv.DictReader((ROOT / "dataset.csv").open())) if (ROOT / "dataset.csv").exists() else []
            row = next((r for r in reversed(rows) if r["workload"] == name), None)
            if not row: return self.send(json.dumps({"error": "No such simulation"}), status=404)
            try:
                model = json.loads((ROOT / "model.json").read_text())["tree"]
                while "feature" in model: model = model["left"] if float(row[model["feature"]]) <= model["threshold"] else model["right"]
                features = {k: f"{float(row[k]):.4g}" for k in ["CPI", "IPC", "icache_miss_rate", "dcache_miss_rate", "branch_rate"]}
                return self.send(json.dumps({"prediction": model["prediction"], "features": features}))
            except Exception as exc: return self.send(json.dumps({"error": f"Train the model first: {exc}"}), status=400)
        if path.path.startswith("/plots/"):
            plot = ROOT / "plots" / Path(path.path).name
            if plot.exists(): return self.send(plot.read_bytes(), "image/svg+xml")
        return self.send("Not found", "text/plain", 404)
    def do_POST(self):
        parsed = urlparse(self.path)
        action = parsed.path.removeprefix("/api/")
        from urllib.parse import parse_qs
        cpu = parse_qs(parsed.query).get("cpu", ["TimingSimpleCPU"])[0]
        if action == "stop":
            self.send(json.dumps({"stopping": True}), status=202)
            Thread(target=httpd.shutdown, daemon=True).start()
            return
        if action not in ("analyze", "compare", "train", "plots"): return self.send("Not found", "text/plain", 404)
        config = None
        if action in ("analyze", "compare"):
            try:
                length = int(self.headers.get("Content-Length", "0"))
                config = json.loads(self.rfile.read(length))
            except Exception:
                return self.send(json.dumps({"error": "Invalid comparison request"}), status=400)
            if not isinstance(config, dict): return self.send(json.dumps({"error": "Invalid comparison settings"}), status=400)
            cpus, workloads = config.get("cpus", []), config.get("workloads", [])
            allowed_cpus = {"AtomicSimpleCPU", "TimingSimpleCPU", "MinorCPU", "O3CPU"}
            known = set(available_workloads())
            expected = 1 if action == "analyze" else 2
            if not isinstance(cpus, list) or len(cpus) != expected or any(not isinstance(c, str) or c not in allowed_cpus for c in cpus) or len(set(cpus)) != expected:
                return self.send(json.dumps({"error": "Choose one CPU for analysis or two different CPUs for comparison"}), status=400)
            if not isinstance(workloads, list) or not workloads or any(not isinstance(w, str) or w not in known for w in workloads):
                return self.send(json.dumps({"error": "Select one or more valid workloads"}), status=400)
        if cpu not in ("AtomicSimpleCPU", "TimingSimpleCPU", "MinorCPU", "O3CPU"): return self.send(json.dumps({"error": "Unsupported CPU model"}), status=400)
        with lock:
            if state["running"]: return self.send(json.dumps({"error": "Already running"}), status=409)
            state.update(running=True, action=action, log=f"Starting {action}…")
        Thread(target=worker, args=(action, cpu, config), daemon=True).start()
        return self.send(json.dumps({"started": action}), status=202)
    def log_message(self, fmt, *args): pass


if __name__ == "__main__":
    from webbrowser import open as open_browser
    import os
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    httpd = server
    print(f"gem5 Bottleneck Lab is available at http://{HOST}:{PORT}")
    if os.environ.get("GEM5_APP_NO_BROWSER") != "1":
        Thread(target=lambda: open_browser(f"http://{HOST}:{PORT}"), daemon=True).start()
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nApp stopped.")
