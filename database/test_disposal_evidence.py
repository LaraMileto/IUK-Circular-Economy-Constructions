"""Run python database/test_disposal_evidence.py; isolated SQLite tests."""
import sqlite3
import unittest
from pathlib import Path

class DisposalEvidence(unittest.TestCase):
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
        INSERT INTO pruefung VALUES (1,1,'2027-01-01','GEEIGNET','UNBEDENKLICH','Test');
        INSERT INTO region VALUES (1,'Ost');
        INSERT INTO lager VALUES (1,1,'Testlager');
        INSERT INTO lagerplatz VALUES (1,1,'A');
        """)
    def dispose(self, evidence):
        self.db.execute("INSERT INTO verwertung VALUES (1,1,NULL,'2027-01-02','ENTSORGUNG',25,'Testbetrieb',?)",(evidence,))
    def test_null_rejected(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError,'entsorgung_mit_nachweis'):
            self.dispose(None)
    def test_empty_rejected(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError,'entsorgung_mit_nachweis'):
            self.dispose('')
    def test_whitespace_rejected(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError,'entsorgung_mit_nachweis'):
            self.dispose(' \t\r\n\v\f')
    def test_pre_receipt_evidence_accepted(self):
        self.dispose('DEMO-001')
        self.assertEqual(self.db.execute("SELECT planbare_menge FROM v_verfuegbarkeit WHERE material_id=1").fetchone()[0],475)
    def test_evidence_removal_rejected(self):
        self.dispose('DEMO-001')
        with self.assertRaisesRegex(sqlite3.IntegrityError,'entsorgung_mit_nachweis'):
            self.db.execute("UPDATE verwertung SET nachweis=NULL WHERE verwertung_id=1")
    def test_post_receipt_traceability(self):
        self.db.execute("INSERT INTO lagerbewegung (material_id,nach_platz_id,datum,menge,bewegungstyp) VALUES (1,1,'2027-01-01',500,'EINLAGERUNG')")
        with self.db:
            self.dispose('DEMO-002')
            self.db.execute("INSERT INTO lagerbewegung (material_id,von_platz_id,datum,menge,bewegungstyp,verwertung_id) VALUES (1,1,'2027-01-02',25,'AUSLAGERUNG',1)")
        self.assertEqual(self.db.execute("""SELECT g.gebaeude_id,v.nachweis,b.menge
            FROM lagerbewegung b JOIN verwertung v USING(verwertung_id)
            JOIN materialposition m ON m.material_id=v.material_id
            JOIN rueckbauprojekt p USING(projekt_id) JOIN gebaeude g USING(gebaeude_id)
            WHERE b.bewegungstyp='AUSLAGERUNG'""").fetchone(),(1,'DEMO-002',25))
        self.assertEqual(self.db.execute("SELECT physischer_bestand FROM v_lagerbestand WHERE material_id=1").fetchone()[0],475)

if __name__ == "__main__":
    unittest.main()
