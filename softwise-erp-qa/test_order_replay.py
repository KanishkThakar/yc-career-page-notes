"""Run with python3 test_order_replay.py. Uses a synthetic local SQLite database."""
import sqlite3
import unittest


def accept_order(db, order_id, quantity):
    with db:
        if quantity < 1:
            raise ValueError("Quantity must be positive")
        existing = db.execute("SELECT quantity FROM orders WHERE id = ?", (order_id,)).fetchone()
        if existing:
            if existing[0] != quantity:
                raise ValueError("Conflicting order replay")
            return
        db.execute("INSERT INTO orders VALUES (?, ?)", (order_id, quantity))
        update = db.execute("UPDATE stock SET units = units - ? WHERE units >= ?", (quantity, quantity))
        if update.rowcount != 1:
            raise ValueError("Insufficient stock")
        db.execute("INSERT INTO invoices VALUES (?)", (order_id,))


class OrderReplayTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE stock(units INTEGER);
            INSERT INTO stock VALUES (5);
            CREATE TABLE orders(id TEXT PRIMARY KEY, quantity INTEGER);
            CREATE TABLE invoices(order_id TEXT PRIMARY KEY);
        """)

    def state(self):
        return self.db.execute("""
            SELECT units, (SELECT count(*) FROM orders), (SELECT count(*) FROM invoices)
            FROM stock
        """).fetchone()

    def test_identical_replay(self):
        accept_order(self.db, "demo-1", 2)
        accept_order(self.db, "demo-1", 2)
        self.assertEqual(self.state(), (3, 1, 1))

    def test_conflicting_replay(self):
        accept_order(self.db, "demo-1", 2)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            accept_order(self.db, "demo-1", 3)
        self.assertEqual(self.state(), (3, 1, 1))

    def test_rollback_after_inventory_failure(self):
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            accept_order(self.db, "demo-1", 6)
        self.assertEqual(self.state(), (5, 0, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
