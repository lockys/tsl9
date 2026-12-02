import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CHILD = str(HERE / "child.py")
NAMES = ("inherited", "isolated", "ignore-env", "missing-pythonpath", "missing-trace-dir")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    raise RuntimeError("Concurrency disabled: external process-tree timeout cleanup is not verified")
    plan = {"nonce": secrets.token_hex(16)}
    plan["stress"] = [[f"stress-{i}", secrets.token_hex(16)] for i in range(24)]
    for name in NAMES:
        plan[name] = [[f"{name}-{i}", secrets.token_hex(16)] for i in range(2)]
    with tempfile.TemporaryDirectory(prefix="argv trace ") as tmp:
        env = os.environ.copy()
        env.pop("ARGV_STRESS_DIR", None)
        env.pop("ARGV_STRESS_RELEASE", None)
        env.update(PYTHONPATH=str(HERE / "hook"), ARGV_TRACE_DIR=tmp, PYTHONDONTWRITEBYTECODE="1")
        if sys.flags.optimize:
            env["PYTHONOPTIMIZE"] = str(sys.flags.optimize)
        else:
            env.pop("PYTHONOPTIMIZE", None)
        p = subprocess.Popen([sys.executable, CHILD, "root", json.dumps(plan)], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        out, err = p.communicate(timeout=120)
        require(p.returncode == 0, "root failed: " + err)
        output = json.loads(out)
        require(output["nonce"] == plan["nonce"], "root invocation nonce mismatch")
        events = [json.loads(f.read_text(encoding="utf-8")) for f in Path(tmp).glob("*.json")]
        require(len(events) == 33, "event loss or unexpected events: " + repr(events))
        require(all(e["shell"] is False for e in events), "unexpected shell")
        root_pid = output["pid"]
        require(len([e for e in events if e["parent_pid"] == root_pid]) == 31, "root inventory mismatch")
        failures = [e for e in events if e["result"] == "creation_failed"]
        require(len(failures) == 1 and failures[0]["error"] == "FileNotFoundError", "missing creation failure")
        require(sum(e["argv"] == [sys.executable, "-c", "import sys; sys.exit(7)"] and e["result"] == "created" for e in events) == 1, "exit-7 creation missing")

        def check_leaf(entry, expected, parent_pid, traced):
            label, nonce = expected
            argv = ["leaf", label, nonce, "space value", 'quote"slash\\', "", "中文", "&|<>^%!"]
            receipt = entry["receipt"]
            require(receipt["argv"] == argv, "leaf received wrong argv: " + repr(receipt))
            matches = [e for e in events if e["argv"] == [sys.executable, CHILD] + argv]
            require(len(matches) == int(traced), "leaf event coverage mismatch: " + repr(expected))
            if traced:
                require(matches[0]["parent_pid"] == parent_pid and matches[0]["result"] == "created"
                        and matches[0]["child_pid"] == entry["popen_pid"], "leaf invocation mismatch")

        require(len(output["stress"]) == len(plan["stress"]), "stress receipt count mismatch")
        require(len({entry["receipt"]["pid"] for entry in output["stress"]}) == len(plan["stress"]),
                "stress actual PID inventory mismatch")
        for entry, expected in zip(output["stress"], plan["stress"]):
            check_leaf(entry, expected, root_pid, True)
        require([g["name"] for g in output["groups"]] == list(NAMES), "group inventory mismatch")
        flags = {"isolated": ["-I"], "ignore-env": ["-E"]}
        for group in output["groups"]:
            name, receipt = group["name"], group["receipt"]
            require(receipt["plan"] == plan[name], "middle invocation nonce mismatch")
            args = [sys.executable, *flags.get(name, []), CHILD, "middle", json.dumps(plan[name])]
            matches = [e for e in events if e["argv"] == args]
            require(len(matches) == 1 and matches[0]["parent_pid"] == root_pid and
                    matches[0]["child_pid"] == group["popen_pid"] and matches[0]["result"] == "created",
                    "middle invocation mismatch: " + name)
            require(len(receipt["leaves"]) == 2, "middle leaf count mismatch")
            for entry, expected in zip(receipt["leaves"], plan[name]):
                check_leaf(entry, expected, receipt["pid"], name == "inherited")
        print(json.dumps({"platform": platform.platform(), "python": sys.version,
                          "root_popen_pid": p.pid, "root_actual_pid": root_pid,
                          "events": events, "independent_receipts": output,
                          "verdict": "controlled Python coverage only; bypasses observed"}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
