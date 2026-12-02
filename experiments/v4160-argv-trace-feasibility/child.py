# All execution and import entrypoints are disabled until process-tree cleanup is verified.
raise RuntimeError("Child execution disabled: external process-tree timeout cleanup is not verified")

import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path


def atomic_json(path, value):
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("x", encoding="utf-8") as f:
        json.dump(value, f)
    os.replace(temporary, path)


def leaf_args(label, nonce):
    return [sys.executable, __file__, "leaf", label, nonce, "space value", 'quote"slash\\', "", "中文", "&|<>^%!"]


def collect(p):
    out, err = p.communicate(timeout=30)
    if p.returncode:
        raise RuntimeError(err)
    return {"popen_pid": p.pid, "receipt": json.loads(out)}


def start_leaf(label, nonce, env=None):
    raise RuntimeError("Process creation disabled: external process-tree timeout cleanup is not verified")


mode = sys.argv[1]
if mode in ("root", "middle"):
    raise RuntimeError("Process creation disabled: external process-tree timeout cleanup is not verified")
if mode == "leaf":
    marker_dir = os.environ.get("ARGV_STRESS_DIR")
    if marker_dir:
        directory = Path(marker_dir)
        nonce = sys.argv[3]
        atomic_json(directory / (nonce + ".ready"), {"pid": os.getpid(), "nonce": nonce})
        deadline = time.monotonic() + 60
        release = directory / "release.json"
        while not release.is_file():
            if time.monotonic() >= deadline:
                raise RuntimeError("stress release timed out")
            time.sleep(0.01)
        if json.loads(release.read_text(encoding="utf-8")) != {"nonce": os.environ["ARGV_STRESS_RELEASE"]}:
            raise RuntimeError("invalid stress release")
    print(json.dumps({"pid": os.getpid(), "argv": sys.argv[1:]}, ensure_ascii=True))
elif mode == "middle":
    plan = json.loads(sys.argv[2])
    leaves = [collect(start_leaf(label, nonce)) for label, nonce in plan]
    print(json.dumps({"pid": os.getpid(), "plan": plan, "leaves": leaves}))
elif mode == "root":
    plan = json.loads(sys.argv[2])
    root_pid = os.getpid()
    # The barrier exercises concurrent Popen; ready/release establishes overlapping lifetimes.
    with tempfile.TemporaryDirectory(prefix="argv-ready-") as tmp:
        directory = Path(tmp)
        env = os.environ.copy()
        env.update(ARGV_STRESS_DIR=tmp, ARGV_STRESS_RELEASE=plan["nonce"])
        barrier = threading.Barrier(len(plan["stress"]))
        def stress_start(item):
            barrier.wait(timeout=30)
            return start_leaf(*item, env=env)
        processes = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(plan["stress"])) as pool:
            futures = [pool.submit(stress_start, item) for item in plan["stress"]]
            try:
                for future in futures:
                    processes.append(future.result(timeout=40))
                deadline = time.monotonic() + 40
                paths = [directory / (nonce + ".ready") for _, nonce in plan["stress"]]
                while not all(path.is_file() for path in paths):
                    if any(p.poll() is not None for p in processes):
                        raise RuntimeError("stress child exited before all ready")
                    if time.monotonic() >= deadline:
                        raise RuntimeError("stress ready timed out")
                    time.sleep(0.01)
                ready = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
                if any(r.get("nonce") != item[1] or not isinstance(r.get("pid"), int)
                       for r, item in zip(ready, plan["stress"])):
                    raise RuntimeError("invalid stress ready marker")
                if len({r["pid"] for r in ready}) != len(ready) or any(p.poll() is not None for p in processes):
                    raise RuntimeError("stress children not all alive")
                atomic_json(directory / "release.json", {"nonce": plan["nonce"]})
                stress = [collect(p) for p in processes]
                if any(r["pid"] != entry["receipt"]["pid"] for r, entry in zip(ready, stress)):
                    raise RuntimeError("stress ready PID mismatch")
            finally:
                # Include successful starts even when another future failed.
                for future in futures:
                    try:
                        p = future.result(timeout=40)
                    except Exception:
                        continue
                    if p.poll() is None:
                        p.kill()
                    p.communicate()
    groups = []
    for name, flags, removed in [("inherited", [], ()), ("isolated", ["-I"], ()),
                                 ("ignore-env", ["-E"], ()),
                                 ("missing-pythonpath", [], ("PYTHONPATH",)),
                                 ("missing-trace-dir", [], ("ARGV_TRACE_DIR",))]:
        env = {k: v for k, v in os.environ.items() if k.upper() not in removed}
        args = [sys.executable, *flags, __file__, "middle", json.dumps(plan[name])]
        p = subprocess.Popen(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, encoding="utf-8")
        groups.append({"name": name, **collect(p)})
    try:
        subprocess.run([os.path.join(os.path.dirname(__file__), "missing-executable-xyz")], timeout=15, check=True)
        raise RuntimeError("missing executable unexpectedly started")
    except FileNotFoundError:
        pass
    p = subprocess.run([sys.executable, "-c", "import sys; sys.exit(7)"], timeout=15)
    if p.returncode != 7:
        raise RuntimeError("exit status not propagated")
    print(json.dumps({"pid": root_pid, "nonce": plan["nonce"], "stress": stress, "groups": groups}))
else:
    raise ValueError(mode)
