"""Fail-closed regression checks; these do not test process-tree cleanup."""
import importlib.util
import os
import runpy
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent


class DisabledEntrypoints(unittest.TestCase):
    def test_no_process_creation(self):
        # Install the real hook over a blocking constructor: replacing Popen itself
        # would hide calls when sitecustomize has already wrapped __init__.
        with patch.dict("os.environ", {"ARGV_TRACE_DIR": ""}), \
                patch.object(subprocess.Popen, "__init__", side_effect=AssertionError("spawned")) as blocked:
            runpy.run_path(str(HERE / "hook" / "sitecustomize.py"))
            try:
                with self.assertRaisesRegex(AssertionError, "spawned"):
                    subprocess.Popen(["never-started"])
                blocked.assert_called_once()
                blocked.reset_mock()
                with patch.object(sys, "argv", ["verify.py"]), \
                        self.assertRaisesRegex(RuntimeError, "disabled"):
                    runpy.run_path(str(HERE / "verify.py"), run_name="__main__")

                with tempfile.TemporaryDirectory() as tmp, \
                        patch.dict("os.environ", {"ARGV_STRESS_DIR": tmp,
                                                  "ARGV_STRESS_RELEASE": "release"}), \
                        patch.object(time, "sleep", side_effect=AssertionError("waited")) as sleep:
                    real_open, real_replace = Path.open, os.replace
                    marker_open, marker_replace = Mock(), Mock()

                    def is_ready(path):
                        path = Path(path)
                        return path.parent == Path(tmp) and path.name.endswith((".ready", ".ready.tmp"))

                    def checked_open(path, *args, **kwargs):
                        if is_ready(path):
                            marker_open(path, *args, **kwargs)
                        return real_open(path, *args, **kwargs)

                    def checked_replace(src, dst, *args, **kwargs):
                        if is_ready(dst):
                            marker_replace(src, dst, *args, **kwargs)
                        return real_replace(src, dst, *args, **kwargs)

                    with patch.object(Path, "open", checked_open), patch.object(os, "replace", checked_replace):
                        for args in ([], ["unknown"], ["root"], ["middle"],
                                     ["leaf"], ["leaf", "label", "nonce"]):
                            for entry in ("runpy", "main", "import"):
                                with self.subTest(args=args, entry=entry), \
                                        patch.object(sys, "argv", ["child.py", *args]), \
                                        self.assertRaisesRegex(RuntimeError, "disabled"):
                                    if entry == "import":
                                        spec = importlib.util.spec_from_file_location("disabled_child", HERE / "child.py")
                                        module = importlib.util.module_from_spec(spec)
                                        spec.loader.exec_module(module)
                                    else:
                                        runpy.run_path(str(HERE / "child.py"),
                                                       run_name="__main__" if entry == "main" else None)
                                marker_open.assert_not_called()
                                marker_replace.assert_not_called()
                                self.assertEqual(list(Path(tmp).iterdir()), [])
                    sleep.assert_not_called()
                blocked.assert_not_called()
            finally:
                # Restore the mock before patch restores the original constructor.
                subprocess.Popen.__init__ = blocked


if __name__ == "__main__":
    unittest.main()
