"""Exercise the checkout saga with two real processes, independent stores and a lost reply."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError

from contract import request

ROOT = Path(__file__).resolve().parents[1]


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def server(cmd, cwd, env, base, health):
    with tempfile.TemporaryFile(mode="w+") as log:
        proc = subprocess.Popen(cmd, cwd=cwd, env=dict(os.environ, **env), stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    break
                try:
                    ready = request(base, "GET", health)[0] == 200
                except (URLError, OSError):
                    ready = False
                if ready:
                    yield
                    return
                time.sleep(.1)
            log.seek(0)
            raise RuntimeError(log.read())
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def run(directory):
    api_port, pay_port = port(), port()
    while pay_port == api_port:
        pay_port = port()
    api, pay = f"http://127.0.0.1:{api_port}", f"http://127.0.0.1:{pay_port}"
    ledger = directory / "payment.db"
    api_env = {"SERVER_PORT": str(api_port), "BOOKING_JDBC_URL": f"jdbc:h2:file:{directory}/orders",
               "PAYMENT_API_URL": pay}
    pay_env = {"PAYMENT_DB": str(ledger), "SIMULATE_LOST_REPLY": "1"}

    def java():
        return server(["java", "-jar", "target/designs-1.0.0.jar"], ROOT / "java", api_env, api, "/slots/general")

    def provider():
        return server([sys.executable, "-m", "uvicorn", "app:app", "--port", str(pay_port)],
                      ROOT / "python/payment-provider", pay_env, pay, "/openapi.json")

    def check(method, path, status, data=None):
        actual, body = request(api, method, path, data)
        assert actual == status, (method, path, actual, body)
        return body

    def eventually(path, expected):
        for _ in range(80):
            if request(api, "GET", path) == (200, expected):
                return
            time.sleep(.1)
        raise AssertionError(f"Projection did not appear: {path}")

    good = {"units": 2, "unitYen": 4800}
    with java(), provider():
        assert check("PUT", "/checkouts/alpha", 503, good)["code"] == "payment_unconfirmed"
        assert check("GET", "/checkouts/alpha", 200)["phase"] == "AWAITING_PAYMENT"
        assert check("GET", "/inventory/workshop-kit", 200)["available"] == 10
        check("GET", "/shipments/alpha", 404)
        with sqlite3.connect(ledger) as db:
            assert db.execute("SELECT yen, status FROM charges WHERE id='co_alpha'").fetchone() == (9600, "APPROVED")
    # Restart both processes using their original files after the remote commit.
    with java(), provider():
        with ThreadPoolExecutor(max_workers=4) as pool:
            replies = list(pool.map(lambda _: check("POST", "/checkouts/alpha/resume", 200), range(4)))
        assert all(reply["phase"] == "COMPLETE" for reply in replies)
        assert check("PUT", "/checkouts/alpha", 200, good)["phase"] == "COMPLETE"
        check("PUT", "/checkouts/alpha", 409, {"units": 3, "unitYen": 4800})
        check("POST", "/orders/co_alpha/cancel", 409)
        assert check("GET", "/inventory/workshop-kit", 200)["available"] == 10
        assert check("GET", "/shipments/alpha", 200)["state"] == "SCHEDULED"
        eventually("/notifications/alpha", {"checkoutId": "alpha", "state": "RECORDED"})
        eventually("/reports/orders/co_alpha", {"orderId": "co_alpha", "totalYen": 9600})

        assert check("PUT", "/checkouts/no-stock", 200, {"units": 11, "unitYen": 100})["phase"] == "REJECTED_STOCK"
        assert check("GET", "/orders/co_no-stock", 200)["state"] == "CANCELLED"
        check("PUT", "/checkouts/declined", 503, {"units": 2, "unitYen": 60000})
        assert check("GET", "/inventory/workshop-kit", 200)["available"] == 8
        assert check("POST", "/checkouts/declined/resume", 200)["phase"] == "REJECTED_PAYMENT"
        assert check("POST", "/checkouts/declined/resume", 200)["phase"] == "REJECTED_PAYMENT"
        assert check("GET", "/inventory/workshop-kit", 200)["available"] == 10
        check("GET", "/shipments/declined", 404)
        check("GET", "/notifications/declined", 404)
        assert check("PUT", "/orders/bulk", 200, {"units": 10, "unitYen": 101})["totalYen"] == 909
        check("POST", "/orders/bulk/pay", 409)
        check("POST", "/orders/bulk/cancel", 200)
        check("POST", "/orders/bulk/confirm", 409)
        with sqlite3.connect(ledger) as db:
            assert db.execute("SELECT count(*) FROM charges").fetchone()[0] == 2
    print("Checkout recovery passed: lost reply, two restarts, concurrent retries, one charge, stock compensation, shipping and notification.")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        run(Path(directory))
