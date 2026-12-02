"""Controlled experiment only: trace Python Popen construction, not OS-wide processes."""
import json
import os
import subprocess
import uuid

_original = subprocess.Popen.__init__


def traced(self, args, *pos, **kw):
    event = {"parent_pid": os.getpid(), "argv": args, "cwd": os.getcwd(),
             "shell": kw.get("shell", False)}
    try:
        _original(self, args, *pos, **kw)
    except BaseException as exc:
        event.update(result="creation_failed", error=type(exc).__name__)
        _record(event)
        raise
    event.update(result="created", child_pid=self.pid)
    _record(event)


def _record(event):
    # Independent files avoid inter-process append races. No claim of durable logging.
    directory = os.environ.get("ARGV_TRACE_DIR")
    if not directory:
        return
    path = os.path.join(directory, uuid.uuid4().hex + ".json")
    with open(path, "x", encoding="utf-8") as out:
        json.dump(event, out, ensure_ascii=True)


subprocess.Popen.__init__ = traced
