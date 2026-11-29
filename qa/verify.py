"""Start each variant with a fresh local database and run the shared contract."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from contract import contract, request

ROOT = Path(__file__).resolve().parents[1]
STYLES = ("script", "lite", "aggregate", "functional")


def verify(runtime, style, directory):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = dict(os.environ, BOOKING_STYLE=style, BOOKING_DB=str(directory / f"{style}.db"),
               BOOKING_JDBC_URL=f"jdbc:h2:file:{directory}/{style}-h2", SERVER_PORT=str(port))
    if runtime == "python":
        cwd = ROOT / "python/api"
        cmd = [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", str(port)]
    else:
        cwd = ROOT / "java"
        cmd = ["java", "-jar", "target/designs-1.0.0.jar"]
    base = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryFile(mode="w+") as log:
        proc = subprocess.Popen(cmd, env=env, cwd=cwd, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    log.seek(0)
                    raise RuntimeError(log.read())
                try:
                    if request(base, "GET", "/slots/general")[0] == 200:
                        break
                except (URLError, OSError):
                    pass
                time.sleep(0.1)
            else:
                log.seek(0)
                raise TimeoutError("Backend did not start\n" + log.read())
            print(f"{runtime}/{style}: {contract(base)} HTTP checks passed", flush=True)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime", choices=["python", "java", "both"])
    choice = parser.parse_args().runtime
    with tempfile.TemporaryDirectory() as directory:
        for runtime in (("python", "java") if choice == "both" else (choice,)):
            for style in STYLES:
                verify(runtime, style, Path(directory))
