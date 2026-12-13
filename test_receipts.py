"""Tests for receipt files and database error handling.  Run: python -m unittest -v"""
import os
import sqlite3
import tempfile
import unittest

from database import Database
from receipts import ReceiptError, open_receipt, read_receipt, save_receipt


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = os.path.join(self.temp.name, "receipts")
        self.db = Database(":memory:")
        self.user = self.db.authenticate("2026-12345", "student123")
        tea = self.db.list_items(keyword="Iced Tea")[0].id
        self.order = self.db.place_order(self.user["id"], {tea: 2}, "GCash")

    def tearDown(self):
        self.db.conn.close()
        self.temp.cleanup()

    def test_save_and_read(self):
        save_receipt(self.order, self.folder)
        text = read_receipt(self.order["ref"], self.folder)
        self.assertIn("2 x Iced Tea", text)
        self.assertIn("₱50.00", text)

    def test_update_after_cancel(self):
        save_receipt(self.order, self.folder)
        cancelled = self.db.cancel_order(self.order["id"], self.user["id"])
        text = open_receipt(cancelled, self.folder)
        self.assertIn("Refunded", text)
        self.assertIn("Status:   Cancelled", text)

    def test_missing_file_is_reported_then_recreated(self):
        with self.assertRaises(ReceiptError):
            read_receipt("QB-99999", self.folder)
        self.assertIn(self.order["ref"], open_receipt(self.order, self.folder))

    def test_cannot_save(self):
        blocker = os.path.join(self.temp.name, "not_a_folder")
        with open(blocker, "w", encoding="utf-8") as file:
            file.write("x")
        with self.assertRaises(ReceiptError):
            save_receipt(self.order, blocker)

    def test_damaged_receipt(self):
        path = save_receipt(self.order, self.folder)
        with open(path, "wb") as file:
            file.write(b"\xff\xfe\xfa")
        with self.assertRaises(ReceiptError):
            read_receipt(self.order["ref"], self.folder)

    def test_damaged_database_raises_database_error(self):
        path = os.path.join(self.temp.name, "broken.db")
        with open(path, "wb") as file:
            file.write(b"this is not a database" * 100)
        with self.assertRaises(sqlite3.DatabaseError):
            Database(path)


if __name__ == "__main__":
    unittest.main()
