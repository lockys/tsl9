"""Windows-only negative test: a failed MSVC setup must stop the runner."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SETUP = 'call "C:\\Program Files (x86)\\Microsoft Visual Studio\\2022\\BuildTools\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul'


class SetupFailureTest(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "requires Windows cmd.exe")
    def test_setup_failure_stops_before_compilation(self):
        source = (HERE / "run-msvc.cmd").read_bytes()
        needle = SETUP.encode("ascii")
        self.assertEqual(source.count(needle), 1)
        for status, message in ((7, b"setup failed"), (-1, b"setup failed"),
                                (0, b"setup incomplete")):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                modified = source.replace(needle, f"call cmd.exe /c exit {status}".encode("ascii"))
                runner = root / "run-msvc.cmd"
                runner.write_bytes(modified)
                (root / "cl.cmd").write_text("@echo invoked > compiler-invoked.txt\r\n@exit /b 7\r\n", encoding="ascii")
                env = os.environ.copy()
                system_root = next(value for key, value in env.items() if key.upper() == "SYSTEMROOT")
                env["PATH"] = str(root) + os.pathsep + str(Path(system_root) / "System32")
                # The runner must clear inherited success markers before setup.
                env["VSCMD_VER"] = "inherited"
                env["VCToolsInstallDir"] = "inherited"
                process = subprocess.run([env.get("COMSPEC", "cmd.exe"), "/d", "/c", str(runner)],
                                         cwd=root, env=env, capture_output=True, timeout=30, check=False)
                self.assertEqual(process.returncode, 1, process.stdout + process.stderr)
                self.assertIn(message, process.stdout)
                self.assertEqual(sorted(p.name for p in root.iterdir()), ["cl.cmd", "run-msvc.cmd"])


if __name__ == "__main__":
    unittest.main()
