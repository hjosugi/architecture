import ast
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from booking import rules, storage, transaction_script
from booking.model import Receipt, Reserve
from booking.public import BookingFeed
from booking.reserve import handler
from database import Database
from reporting.projection import Reports, SCHEMA


class DesignTests(unittest.TestCase):
    def test_pure_decision_and_injected_port(self):
        self.assertEqual(rules.decide(2, 2, 2), rules.Reserved(0))
        self.assertEqual(rules.decide(1, 2, 2), rules.Refused("sold_out"))
        self.assertEqual(rules.decide(6, 2, 3), rules.Refused("invalid_group"))

        class Memory:
            def reserve_once(self, cmd, decision):
                return Receipt(cmd.slot, cmd.request_id, cmd.seats, decision(5, 2, cmd.seats))

        self.assertEqual(handler(Memory(), rules.functional)(Reserve("studio", "demo", 2)).remaining, 3)

    def test_event_redelivery_after_consumer_commit_and_restart(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "demo.db"
            db = Database(path)
            with db.connection() as conn:
                conn.executescript(storage.SCHEMA + SCHEMA)
            result = transaction_script.reserve(db, Reserve("general", "receipt", 2))
            feed = BookingFeed(db)
            event, = feed.pending()
            Reports(db, feed).apply(event)
            restarted = Database(path)
            reports = Reports(restarted, BookingFeed(restarted))
            self.assertEqual(reports.refresh(), 1)
            self.assertEqual(reports.total("general"), 2)
            self.assertEqual(reports.refresh(), 0)
            self.assertEqual(transaction_script.reserve(restarted, Reserve("general", "receipt", 2)), result)

    def test_outbox_failure_rolls_back_the_whole_booking(self):
        with TemporaryDirectory() as temp:
            db = Database(Path(temp) / "demo.db")
            with db.connection() as conn:
                conn.executescript(storage.SCHEMA)
                conn.execute("CREATE TRIGGER fail_insert BEFORE INSERT ON booking_outbox "
                             "BEGIN SELECT RAISE(ABORT, 'unavailable'); END;")
            cmd = Reserve("general", "same-intent", 2)
            with self.assertRaises(sqlite3.IntegrityError):
                transaction_script.reserve(db, cmd)
            with db.connection() as conn:
                self.assertEqual(storage.get_slot(conn, "general")["remaining"], 8)
                self.assertIsNone(storage.previous(conn, cmd))
                conn.execute("DROP TRIGGER fail_insert")
            self.assertEqual(transaction_script.reserve(db, cmd).remaining, 6)

    def test_static_module_boundaries(self):
        root = Path(__file__).resolve().parents[1]
        for module in ("booking", "reporting", "catalog"):
            for path in (root / module).glob("*.py"):
                for node in ast.walk(ast.parse(path.read_text())):
                    if isinstance(node, ast.ImportFrom) and not node.level:
                        targets = [node.module or ""]
                        if node.module in ("booking", "reporting", "catalog"):
                            targets = [f"{node.module}.{name.name}" for name in node.names]
                    elif isinstance(node, ast.Import):
                        targets = [name.name for name in node.names]
                    else:
                        continue
                    for target in targets:
                        owner = target.split(".")[0]
                        if owner in ("booking", "reporting", "catalog") and owner != module:
                            self.assertEqual((module, target), ("reporting", "booking.public"), path)
                        if path.name in ("rules.py", "model.py", "reserve.py"):
                            self.assertNotIn(owner, {"fastapi", "sqlite3", "database", "pydantic"}, path)
