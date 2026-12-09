"""Run python database/test_transaction_integrity.py."""
import sqlite3
import unittest
from pathlib import Path

class TransactionIntegrity(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        folder = Path(__file__).parent
        for name in ("01_schema.sql","02_setup.sql","03_five_transactions.sql"):
            self.db.executescript((folder/name).read_text(encoding="utf-8"))
    def deviations(self):
        return self.db.execute("SELECT * FROM v_buchungsabweichungen").fetchall()
    def test_demo_reconciles(self):
        self.assertEqual(self.deviations(),[])
    def test_historical_updates_and_deletes(self):
        for table in ("verkaufsposition","lagerbewegung","verwertung"):
            for sql in (f"UPDATE {table} SET menge=menge",f"DELETE FROM {table}"):
                with self.subTest(sql=sql):
                    with self.assertRaisesRegex(sqlite3.IntegrityError,"unveraenderlich"):
                        self.db.execute(sql)
    def test_unmatched_sale_detected(self):
        self.db.execute("INSERT INTO verkauf VALUES (99,2,'2026-11-06')")
        self.db.execute("INSERT INTO verkaufsposition VALUES (99,99,102,NULL,10)")
        self.assertIn(("VERKAUF_OHNE_ABGANG",99,102),self.deviations())
    def test_unmatched_disposal_detected(self):
        self.db.execute("INSERT INTO verwertung VALUES (99,102,NULL,'2026-11-06','ENTSORGUNG',10,'Test','Beleg')")
        self.assertIn(("ENTSORGUNG_OHNE_ABGANG",99,102),self.deviations())
    def test_failed_dispatch_rolls_back_sale(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.db:
                self.db.execute("INSERT INTO verkauf VALUES (99,2,'2026-11-06')")
                self.db.execute("INSERT INTO verkaufsposition VALUES (99,99,102,NULL,10)")
                self.db.execute("INSERT INTO lagerbewegung (material_id,von_platz_id,datum,menge,bewegungstyp,verk_position_id) VALUES (102,1,'2026-11-06',10,'AUSLAGERUNG',99)")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM verkauf WHERE verkauf_id=99").fetchone()[0],0)
        self.assertEqual(self.deviations(),[])
        self.assertEqual(self.db.execute("SELECT physischer_bestand FROM v_lagerbestand WHERE material_id=102").fetchone()[0],375)
    def test_pre_receipt_disposal_not_flagged(self):
        self.db.execute("INSERT INTO materialposition (material_id,projekt_id,erfassungsart,materialart,anfangsmenge,einheit) VALUES (999,1,'CHARGE','Ziegel',100,'Stueck')")
        self.db.execute("INSERT INTO verwertung VALUES (99,999,NULL,'2026-11-06','ENTSORGUNG',10,'Test','Beleg')")
        self.db.execute("INSERT INTO lagerbewegung (material_id,nach_platz_id,datum,menge,bewegungstyp) VALUES (999,2,'2026-11-07',90,'EINLAGERUNG')")
        self.assertEqual(self.deviations(),[])

if __name__ == "__main__":
    unittest.main()
