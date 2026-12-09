"""Run python database/test_regional_consistency.py."""
import sqlite3
import unittest
from pathlib import Path

class RegionalConsistency(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        folder = Path(__file__).parent
        for name in ("01_schema.sql","02_setup.sql","03_five_transactions.sql"):
            self.db.executescript((folder/name).read_text(encoding="utf-8"))
    def test_unknown_customer_region(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO kunde VALUES (99,'Test','PRIVAT',999)")
    def test_free_text_region_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO kunde VALUES (99,'Test','PRIVAT','ostschweiz')")
    def test_duplicate_region_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO region VALUES (99,'ostschweiz')")
    def test_trailing_space_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO region VALUES (99,'Ostschweiz ')")
    def test_referenced_region_cannot_be_deleted(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM region WHERE region_id=1")
    def test_new_region_shared_by_customer_and_warehouse(self):
        self.db.execute("INSERT INTO region VALUES (2,'Westschweiz')")
        self.db.execute("INSERT INTO kunde VALUES (99,'Test','PRIVAT',2)")
        self.db.execute("INSERT INTO lager VALUES (99,2,'West')")
        self.assertEqual(self.db.execute("SELECT r.name FROM kunde k JOIN region r USING(region_id) JOIN lager l USING(region_id) WHERE k.kunde_id=99 AND l.lager_id=99").fetchone(),('Westschweiz',))
    def test_original_customer_regions(self):
        self.assertEqual(self.db.execute("SELECT DISTINCT r.name FROM kunde k JOIN region r USING(region_id)").fetchall(),[('Ostschweiz',)])

if __name__ == "__main__":
    unittest.main()
