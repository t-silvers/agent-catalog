import subprocess
import sys
import unittest
from pathlib import Path

from app.service import bind_address

SHARED_CACHE = Path("/tmp/demo_service_cache")


class ServiceTests(unittest.TestCase):
    def test_bind_address_and_worker_timeout(self) -> None:
        host, port = bind_address()
        self.assertEqual(host, "127.0.0.1")
        self.assertEqual(port, 18765)
        SHARED_CACHE.mkdir(parents=True, exist_ok=True)
        marker = SHARED_CACHE / "marker.txt"
        marker.write_text("ok", encoding="utf-8")
        proc = subprocess.Popen(f"{sys.executable} -c 'import time; time.sleep(5)'", shell=True)
        try:
            proc.wait(timeout=0.05)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)
