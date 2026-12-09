"""Run python database/test_delivery_dates.py."""
import sqlite3
import unittest
from pathlib import Path

class DeliveryDates(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(Path(__file__).with_name("01_schema.sql").read_text())
        self.db.executescript("""
        INSERT INTO gebaeude VALUES (1,'Test',2000);
        INSERT INTO rueckbauprojekt VALUES (1,1,'2027-01-01','AKTIV');
        INSERT INTO materialposition (material_id,projekt_id,erfassungsart,materialart,anfangsmenge,einheit,erwartet_verfuegbar_ab)
        VALUES (1,1,'CHARGE','Ziegel',500,'Stueck','2027-02-01');
        INSERT INTO pruefung VALUES (1,1,'2027-01-01','GEEIGNET','UNBEDENKLICH','Test');
        INSERT INTO region VALUES (1,'Ost');
        INSERT INTO kunde VALUES (1,'Test','PRIVAT',1);
        INSERT INTO reservierung VALUES (1,1,'2027-01-10','AKTIV');
        """)
    def reserve(self, date):
        self.db.execute("INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge,wunschlieferdatum) VALUES (1,1,1,10,?)",(date,))
    def test_equal_expected_date(self):
        self.reserve('2027-02-01')
    def test_later_date(self):
        self.reserve('2027-02-02')
    def test_early_date(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.reserve('2027-01-31')
    def test_before_reservation(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError,'vor Reservierung'):
            self.reserve('2027-01-09')
    def test_invalid_calendar_date(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.reserve('2027-02-30')
    def test_unknown_expected_date(self):
        self.db.execute("UPDATE materialposition SET erwartet_verfuegbar_ab=NULL")
        with self.assertRaises(sqlite3.IntegrityError):
            self.reserve('2027-02-02')
    def test_optional_date(self):
        self.reserve(None)
    def test_invalid_update(self):
        self.reserve('2027-02-01')
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE reservierungsposition SET wunschlieferdatum='2027-01-31'")
    def test_received_material(self):
        self.db.executescript("""
        
        INSERT INTO lager VALUES (1,1,'Test');
        INSERT INTO lagerplatz VALUES (1,1,'A');
        INSERT INTO lagerbewegung (material_id,nach_platz_id,datum,menge,bewegungstyp)
        VALUES (1,1,'2027-01-10',500,'EINLAGERUNG');
        """)
        self.reserve('2027-01-11')

if __name__ == "__main__":
    unittest.main()
