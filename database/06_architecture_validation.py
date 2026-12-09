"""Aufgabe 6: reproduce the Regionallager West experiment on an in-memory copy."""
from contextlib import closing
from pathlib import Path
import hashlib
import sqlite3

folder = Path(__file__).resolve().parent
source = folder / "zweitbau.sqlite"
reports = folder / "05_SQL_analyses.sql"

def check(actual, expected, label):
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")
    print(f"PASS | {label}: {actual}")

def schema(db):
    return db.execute(
        "SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY type, name"
    ).fetchall()

def analyses(db):
    result, statement = [], ""
    for line in reports.read_text(encoding="utf-8").splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            cursor = db.execute(statement)
            if cursor.description is not None:
                result.append(cursor.fetchall())
            statement = ""
    if statement.strip() or len(result) != 2:
        raise AssertionError("Expected exactly two complete SQL reports")
    return result

def availability(db, material_id):
    return db.execute(
        """SELECT physischer_bestand, offen_reserviert, frei_verfuegbar
           FROM v_verfuegbarkeit WHERE material_id=?""", (material_id,)
    ).fetchone()

def digest():
    return hashlib.sha256(source.read_bytes()).hexdigest()

original_hash = digest()
with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original, \
     closing(sqlite3.connect(":memory:")) as db:
    original.backup(db)
    db.execute("PRAGMA foreign_keys=ON")
    before = schema(db)
    check(db.execute("SELECT * FROM v_buchungsabweichungen").fetchall(), [], "Baseline booking reconciliation")
    check(db.execute("PRAGMA integrity_check").fetchone(), ("ok",), "Baseline integrity")
    check(db.execute("PRAGMA foreign_key_check").fetchall(), [], "Baseline foreign keys")
    check(availability(db, 102), (375, 50, 325), "Ost baseline")
    baseline_reports = analyses(db)
    check(baseline_reports, [[
        ('2026-11', 'Ostschweiz', 'Backsteine', 'Stueck', 100, 1, None),
        ('2026-11', 'Ostschweiz', 'Fenster', 'Stueck', 1, 1, None),
        ('AKTUELL', 'Ostschweiz', 'Backsteine', 'Stueck', None, None, 50),
    ], [
        ('2026-10','Ostschweiz','Regionallager Ost','Backsteine','Stueck',500,0,0,0,0,500,500,1),
        ('2026-10','Ostschweiz','Regionallager Ost','Fenster','Stueck',1,0,0,0,0,1,1,1),
        ('2026-11','Ostschweiz','Regionallager Ost','Backsteine','Stueck',0,100,25,0,0,-125,375,2),
        ('2026-11','Ostschweiz','Regionallager Ost','Fenster','Stueck',0,1,0,0,0,-1,0,1),
    ]], "Baseline SQL reports")

    # All data are fictional. IDs and dates are test fixture choices.
    with db:
        db.execute("INSERT INTO region VALUES (2,'Westschweiz')")
        db.execute("INSERT INTO lager VALUES (2,2,'Regionallager West')")
        db.execute("INSERT INTO lagerplatz VALUES (3,2,'W-01')")
        db.execute("INSERT INTO kunde VALUES (3,'West Testkunde','HANDWERK',2)")
        db.execute("""INSERT INTO materialposition VALUES
            (103,1,'CHARGE','Backsteine',NULL,'GUT',1975,40,'Stueck','2026-11-06','2026-11-06')""")
        db.execute("INSERT INTO pruefung VALUES (3,103,'2026-11-06','GEEIGNET','UNBEDENKLICH','Test')")
        db.execute("""INSERT INTO lagerbewegung
            (material_id,nach_platz_id,datum,menge,bewegungstyp)
            VALUES (103,3,'2026-11-06',40,'EINLAGERUNG')""")
        check(availability(db, 103), (40, 0, 40), "West after receipt")
        db.execute("INSERT INTO reservierung VALUES (3,3,'2026-11-07','AKTIV')")
        db.execute("INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (3,3,103,12)")
        check(availability(db, 103), (40, 12, 28), "West after reservation")
        db.execute("INSERT INTO verkauf VALUES (3,3,'2026-11-08')")
        db.execute("INSERT INTO verkaufsposition VALUES (3,3,103,3,8)")
        db.execute("""INSERT INTO lagerbewegung
            (material_id,von_platz_id,datum,menge,bewegungstyp,verk_position_id)
            VALUES (103,3,'2026-11-08',8,'AUSLAGERUNG',3)""")

    check(availability(db, 103), (32, 4, 28), "West after partial sale")
    check(availability(db, 102), (375, 50, 325), "Ost unchanged")
    check(db.execute("""SELECT SUM(CASE WHEN nach_platz_id=3 THEN menge ELSE -menge END)
        FROM lagerbewegung WHERE material_id=103 AND (nach_platz_id=3 OR von_platz_id=3)
        """).fetchone(), (32,), "W-01 physical stock")
    sales, inventory = analyses(db)
    check(sales, [
        ('2026-11','Ostschweiz','Backsteine','Stueck',100,1,None),
        ('2026-11','Ostschweiz','Fenster','Stueck',1,1,None),
        ('2026-11','Westschweiz','Backsteine','Stueck',8,1,None),
        ('AKTUELL','Ostschweiz','Backsteine','Stueck',None,None,50),
        ('AKTUELL','Westschweiz','Backsteine','Stueck',None,None,4),
    ], "A1 unchanged SQL")
    check(inventory, [
        ('2026-10','Ostschweiz','Regionallager Ost','Backsteine','Stueck',500,0,0,0,0,500,500,1),
        ('2026-10','Ostschweiz','Regionallager Ost','Fenster','Stueck',1,0,0,0,0,1,1,1),
        ('2026-11','Ostschweiz','Regionallager Ost','Backsteine','Stueck',0,100,25,0,0,-125,375,2),
        ('2026-11','Ostschweiz','Regionallager Ost','Fenster','Stueck',0,1,0,0,0,-1,0,1),
        ('2026-11','Westschweiz','Regionallager West','Backsteine','Stueck',40,8,0,0,0,32,32,2),
    ], "A2 unchanged SQL")
    after = schema(db)
    changes = set(before).symmetric_difference(after)
    check(len(changes), 0, "Schema differences")
    check(db.execute("SELECT * FROM v_buchungsabweichungen").fetchall(), [], "Final booking reconciliation")
    check(db.execute("PRAGMA integrity_check").fetchone(), ("ok",), "Final integrity")
    check(db.execute("PRAGMA foreign_key_check").fetchall(), [], "Final foreign keys")

check(digest(), original_hash, "Original SQLite SHA-256 unchanged")
print("PASS | Regionallager West: functional extensibility verified.")
print("Scope: functional test only; no load, concurrency or recovery testing.")
