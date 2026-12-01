"""A second launch restores the owned GUI without bypassing the singleton."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from iris.system.gui_singleton import activate_existing_gui


class ExistingGuiActivationTests(unittest.TestCase):
    def test_authenticated_show_restores_hidden_instance(self) -> None:
        calls: list[tuple[str, str]] = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                body = self.rfile.read(int(self.headers["Content-Length"]))
                calls.append((self.headers.get("Authorization", ""), body.decode()))
                response = json.dumps({"ok": True, "result": {"visible": True, "minimized": False}}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(response)))
                self.end_headers()
                self.wfile.write(response)

            def log_message(self, *_args: object) -> None:
                pass

        with TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            root = Path(tmp)
            (root / "control_host").write_text("127.0.0.1")
            (root / "control_port").write_text(str(server.server_port))
            (root / "control_token").write_text("isolated-test-token")
            (root / "iris_gui.lock").write_text(str(os.getpid()))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                if os.name == "nt":
                    with patch("iris.system.gui_singleton._visible_window_for_pid", return_value=False):
                        self.assertFalse(activate_existing_gui(data_dir=root))
                    with patch("iris.system.gui_singleton._visible_window_for_pid", return_value=True):
                        self.assertTrue(activate_existing_gui(data_dir=root))
                else:
                    self.assertTrue(activate_existing_gui(data_dir=root))
            finally:
                server.shutdown()
                thread.join(timeout=3)

        self.assertEqual(len(calls), 2 if os.name == "nt" else 1)
        self.assertEqual(calls[0][0], "Bearer isolated-test-token")
        self.assertEqual(json.loads(calls[0][1]), {"action": "window.show", "args": {}})

    def test_stale_endpoint_does_not_claim_recovery(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "control_host").write_text("example.com")
            (root / "control_port").write_text("8765")
            (root / "control_token").write_text("isolated-test-token")
            self.assertFalse(activate_existing_gui(data_dir=root))


class SingletonProcessTests(unittest.TestCase):
    @staticmethod
    def _run(root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys._base_executable, "-c",
             "from pathlib import Path; from iris.system.gui_singleton import acquire_gui_singleton; "
             f"print(acquire_gui_singleton(data_dir=Path({str(root)!r}))[0])"],
            capture_output=True, text=True, timeout=10,
        )

    def test_normal_exit_and_immediate_relaunch_ten_times_with_stale_files(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "iris_gui.lock").write_text(str(os.getpid()))
            (root / "control_host").write_text("127.0.0.1")
            (root / "control_port").write_text("8765")
            for _ in range(10):
                result = self._run(root)
                self.assertEqual((result.returncode, result.stdout.strip()), (0, "True"), result.stderr)

    def test_abnormal_exit_recovers_five_times_without_touching_other_processes(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            holder = (
                "from pathlib import Path; from iris.system.gui_singleton import acquire_gui_singleton; "
                f"assert acquire_gui_singleton(data_dir=Path({str(root)!r}))[0]; "
                "print('HELD', flush=True); import time; time.sleep(30)"
            )
            for _ in range(5):
                proc = subprocess.Popen(
                    [sys._base_executable, "-c", holder],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                try:
                    self.assertEqual(proc.stdout.readline().strip(), "HELD")
                    self.assertEqual(self._run(root).stdout.strip(), "False")
                finally:
                    proc.kill()  # This test owns this exact isolated holder.
                    proc.wait(timeout=10)
                    proc.stdout.close()
                    proc.stderr.close()
                self.assertEqual(self._run(root).stdout.strip(), "True")

    def test_two_simultaneous_launches_have_one_owner(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            barrier = root / "go"
            release = root / "release"
            script = f"""
import os
import time
from pathlib import Path
from iris.system.gui_singleton import acquire_gui_singleton
root = Path({str(root)!r})
while not (root / "go").exists():
    time.sleep(0.01)
ok = acquire_gui_singleton(data_dir=root)[0]
(root / f"result-{{os.getpid()}}").write_text(str(ok))
while ok and not (root / "release").exists():
    time.sleep(0.01)
"""
            procs = [subprocess.Popen([sys._base_executable, "-c", script]) for _ in range(2)]
            try:
                barrier.touch()
                deadline = time.monotonic() + 10
                while len(list(root.glob("result-*"))) < 2 and time.monotonic() < deadline:
                    time.sleep(0.02)
                results = sorted(path.read_text() for path in root.glob("result-*"))
                self.assertEqual(results, ["False", "True"])
            finally:
                release.touch()
                for proc in procs:
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        proc.kill()  # Only these isolated children are owned by this test.
                        proc.wait(timeout=10)


if __name__ == "__main__":
    unittest.main()
