import sqlite3
import unittest
from pathlib import Path

class ReservationIntegrity(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        for name in ('01_schema.sql','02_setup.sql','03_five_transactions.sql'):
            self.db.executescript(Path(__file__).with_name(name).read_text(encoding='utf-8'))

    def reject(self, sql):
        before = list(self.db.iterdump())
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(sql)
        self.assertEqual(before, list(self.db.iterdump()))

    def test_excessive_increase(self):
        self.reject('UPDATE reservierungsposition SET menge=1000 WHERE res_position_id=2')

    def test_below_sold(self):
        self.reject('UPDATE reservierungsposition SET menge=99 WHERE res_position_id=2')

    def test_valid_increase(self):
        self.db.execute('UPDATE reservierungsposition SET menge=475 WHERE res_position_id=2')
        self.assertEqual(self.db.execute('SELECT frei_verfuegbar FROM v_verfuegbarkeit WHERE material_id=102').fetchone(), (0,))

    def test_premature_completion(self):
        self.reject("UPDATE reservierung SET status='ERLEDIGT' WHERE reservierung_id=2")

    def test_completion_after_handover(self):
        self.db.execute("INSERT INTO verkauf VALUES (3,2,'2026-11-06')")
        self.db.execute('INSERT INTO verkaufsposition VALUES (3,3,102,2,50)')
        self.reject("UPDATE reservierung SET status='ERLEDIGT' WHERE reservierung_id=2")
        self.db.execute("INSERT INTO lagerbewegung VALUES (6,102,2,NULL,'2026-11-06',50,'AUSLAGERUNG',3,NULL)")
        self.db.execute("UPDATE reservierung SET status='ERLEDIGT' WHERE reservierung_id=2")
        self.assertEqual(self.db.execute('SELECT status FROM reservierung WHERE reservierung_id=2').fetchone(), ('ERLEDIGT',))

    def test_cancellation_preserves_sales(self):
        self.db.execute("UPDATE reservierung SET status='STORNIERT' WHERE reservierung_id=2")
        self.assertEqual(self.db.execute('SELECT offen_reserviert,frei_verfuegbar FROM v_verfuegbarkeit WHERE material_id=102').fetchone(), (0,375))
        self.assertEqual(self.db.execute('SELECT menge FROM verkaufsposition WHERE verk_position_id=2').fetchone(), (100,))
        self.reject("UPDATE reservierung SET status='AKTIV' WHERE reservierung_id=2")

    def test_identity_and_deletion(self):
        self.reject('UPDATE reservierungsposition SET material_id=101 WHERE res_position_id=2')
        self.reject('UPDATE reservierung SET kunde_id=1 WHERE reservierung_id=2')
        self.reject('DELETE FROM reservierungsposition WHERE res_position_id=2')

    def test_empty_completion(self):
        self.db.execute("INSERT INTO reservierung VALUES (3,2,'2026-11-06','AKTIV')")
        self.reject("UPDATE reservierung SET status='ERLEDIGT' WHERE reservierung_id=3")

if __name__ == '__main__':
    unittest.main()
