"""Isolated regression tests; run python database/test_pre_receipt_disposal.py."""
import sqlite3
import unittest
from pathlib import Path

class PreReceiptDisposal(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(Path(__file__).with_name("01_schema.sql").read_text())
        self.db.executescript("""
        INSERT INTO gebaeude VALUES (1,'Test',2000);
        INSERT INTO rueckbauprojekt VALUES (1,1,'2027-01-01','AKTIV');
        INSERT INTO materialposition (material_id,projekt_id,erfassungsart,materialart,anfangsmenge,einheit)
        VALUES (1,1,'CHARGE','Ziegel',500,'Stueck');
        INSERT INTO pruefung VALUES (1,1,'2027-01-01','GEEIGNET','UNBEDENKLICH','Test');
        INSERT INTO region VALUES (1,'Ost');
        INSERT INTO lager VALUES (1,1,'Testlager');
        INSERT INTO lagerplatz VALUES (1,1,'A');
        INSERT INTO kunde VALUES (1,'Test','PRIVAT','Ost');
        INSERT INTO reservierung VALUES (1,1,'2027-01-01','AKTIV');
        """)
    def dispose(self, qty):
        self.db.execute("INSERT INTO verwertung VALUES (1,1,NULL,'2027-01-02','ENTSORGUNG',?,'Test','Beleg')",(qty,))
    def receive(self, qty):
        self.db.execute("INSERT INTO lagerbewegung (material_id,nach_platz_id,datum,menge,bewegungstyp) VALUES (1,1,'2027-01-03',?,'EINLAGERUNG')",(qty,))
    def availability(self):
        return self.db.execute("SELECT planbare_menge,physischer_bestand,frei_verfuegbar,ungedeckte_reservierungsmenge FROM v_verfuegbarkeit WHERE material_id=1").fetchone()
    def test_loss_reduces_planning(self):
        self.dispose(100)
        self.assertEqual(self.availability(),(400,0,400,0))
    def test_receipt_limit(self):
        self.dispose(100)
        with self.assertRaises(sqlite3.IntegrityError):
            self.receive(401)
        self.receive(400)
        self.assertEqual(self.availability(),(400,400,400,0))
    def test_uncovered_commitment(self):
        self.db.execute("INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (1,1,1,450)")
        self.dispose(100)
        self.assertEqual(self.availability(),(400,0,0,50))
    def test_excess_disposal_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.dispose(501)
    def test_post_receipt_disposal_not_double_counted(self):
        self.receive(500)
        self.dispose(100)
        self.db.execute("INSERT INTO lagerbewegung (material_id,von_platz_id,datum,menge,bewegungstyp,verwertung_id) VALUES (1,1,'2027-01-04',100,'AUSLAGERUNG',1)")
        self.assertEqual(self.availability(),(400,400,400,0))

if __name__ == "__main__":
    unittest.main()
