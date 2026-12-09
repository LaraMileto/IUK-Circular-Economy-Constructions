"""Run with python database/test_piece_quantities.py; uses an isolated in-memory DB."""
import sqlite3
import unittest
from pathlib import Path

class PieceQuantities(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(Path(__file__).with_name("01_schema.sql").read_text())
        self.db.executescript("""
        INSERT INTO gebaeude VALUES (1,'Test',2000);
        INSERT INTO rueckbauprojekt VALUES (1,1,'2027-01-01','AKTIV');
        INSERT INTO materialposition (material_id,projekt_id,erfassungsart,materialart,anfangsmenge,einheit)
        VALUES (1,1,'CHARGE','Ziegel',500,'Stueck'),(2,1,'CHARGE','Holz',2.5,'m3');
        INSERT INTO pruefung VALUES (1,1,'2027-01-01','GEEIGNET','UNBEDENKLICH','Test');
        INSERT INTO region VALUES (1,'Ost');
        INSERT INTO kunde VALUES (1,'Test','PRIVAT',1);
        INSERT INTO reservierung VALUES (1,1,'2027-01-01','AKTIV');
        """)
    def test_fractional_initial_pieces_rejected(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'ganzzahlig'):
            self.db.execute("INSERT INTO materialposition (projekt_id,erfassungsart,materialart,anfangsmenge,einheit) VALUES (1,'CHARGE','Ziegel',1.5,'Stueck')")
    def test_fractional_reservation_rejected(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'ganzzahlig'):
            self.db.execute("INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (1,1,1,150.5)")
    def test_integer_reservation_accepted(self):
        self.db.execute("INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (1,1,1,150)")
        self.assertEqual(self.db.execute("SELECT frei_verfuegbar FROM v_verfuegbarkeit WHERE material_id=1").fetchone()[0],350)
    def test_fractional_update_rejected(self):
        self.db.execute("INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (1,1,1,150)")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'ganzzahlig'):
            self.db.execute("UPDATE reservierungsposition SET menge=150.5 WHERE res_position_id=1")
    def test_continuous_quantity_accepted(self):
        self.assertEqual(self.db.execute("SELECT anfangsmenge FROM materialposition WHERE material_id=2").fetchone()[0],2.5)

if __name__ == "__main__":
    unittest.main()
