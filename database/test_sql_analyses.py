"""Validate actual A1/A2 queries against fictional case data."""
import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).parent

def query_parts():
    source = (ROOT / "05_SQL_analyses.sql").read_text(encoding="utf-8")
    a1, a2 = source.split("-- A2:", 1)
    return a1, "-- A2:" + a2

def reporting_issues(db):
    issues = db.execute("SELECT art, beleg_id FROM v_buchungsabweichungen").fetchall()
    for table in ("verkauf", "lagerbewegung"):
        issues += db.execute(
            f"SELECT '{table}: invalid date', datum FROM {table} "
            "WHERE date(datum,'+0 days') IS NULL OR date(datum,'+0 days') <> datum"
        ).fetchall()
    return issues

class SQLAnalyses(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        for name in ("01_schema.sql", "02_setup.sql", "03_five_transactions.sql"):
            self.db.executescript((ROOT / name).read_text(encoding="utf-8"))
        self.a1, self.a2 = query_parts()

    def test_reconciliation(self):
        self.assertEqual(reporting_issues(self.db), [])

    def test_a1_baseline(self):
        self.assertEqual(set(self.db.execute(self.a1)), {
            ("2026-11","Ostschweiz","Fenster","Stueck",1,1,None),
            ("2026-11","Ostschweiz","Backsteine","Stueck",100,1,None),
            ("AKTUELL","Ostschweiz","Backsteine","Stueck",None,None,50)
        })

    def test_a2_baseline(self):
        rows = {(r[0],r[3]): r for r in self.db.execute(self.a2)}
        self.assertEqual(rows[("2026-10","Backsteine")][5:],
                         (500,0,0,0,0,500,500,1))
        self.assertEqual(rows[("2026-11","Backsteine")][5:],
                         (0,100,25,0,0,-125,375,2))
        self.assertEqual(rows[("2026-11","Fenster")][11],0)

    def test_transfer_and_inactive_month(self):
        self.db.executescript("""
        INSERT INTO region VALUES (2,'Westschweiz');
        INSERT INTO lager VALUES (2,2,'West');
        INSERT INTO lagerplatz VALUES (3,2,'W-01');
        INSERT INTO lagerbewegung VALUES
          (6,102,2,3,'2027-01-10',10,'UMLAGERUNG',NULL,NULL);
        """)
        rows = {(r[0],r[1],r[3]):r for r in self.db.execute(self.a2)}
        self.assertEqual(rows[("2026-12","Ostschweiz","Backsteine")][11:],(375,0))
        east=rows[("2027-01","Ostschweiz","Backsteine")]
        west=rows[("2027-01","Westschweiz","Backsteine")]
        self.assertEqual((east[9],west[8],east[11],west[11]),(10,10,365,10))
        self.assertEqual(east[11]+west[11],375)

    def test_multiple_partial_sales(self):
        self.db.executescript("""
        BEGIN;
        INSERT INTO verkauf VALUES (3,2,'2026-11-06');
        INSERT INTO verkaufsposition VALUES (3,3,102,2,20);
        INSERT INTO lagerbewegung VALUES
          (6,102,2,NULL,'2026-11-06',20,'AUSLAGERUNG',3,NULL);
        COMMIT;
        """)
        rows=list(self.db.execute(self.a1))
        self.assertIn(("2026-11","Ostschweiz","Backsteine","Stueck",120,2,None),rows)
        self.assertIn(("AKTUELL","Ostschweiz","Backsteine","Stueck",None,None,30),rows)

if __name__ == "__main__":
    unittest.main()
