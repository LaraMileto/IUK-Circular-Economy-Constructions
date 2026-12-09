"""Aufgabe 6: isolated tests of shared IDs and a versioned CSV inspection interface.
Fictional partner records; not a production integration or a measured partner KPI.
Run: python3 database/07_partner_interface_validation.py
"""
import csv
import hashlib
import io
import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import date

source = Path(__file__).resolve().parent / "zweitbau.sqlite"
fields = ("version", "material_id", "pruefdatum", "ergebnis", "schadstoffstatus", "pruefer")
fixture = """version,material_id,pruefdatum,ergebnis,schadstoffstatus,pruefer
1,102,2026-11-09,GEEIGNET,UNBEDENKLICH,Testpartner A
1,999,2026-11-09,GEEIGNET,UNBEDENKLICH,Testpartner B
1,102,2026-11-09,GEEIGNET,,Testpartner C
"""

def require(condition, message):
    if not condition:
        raise AssertionError(message)

def import_record(db, row):
    if set(row) != set(fields) or any(not row.get(f) or not row[f].strip() for f in fields):
        raise ValueError("Pflichtfeld fehlt oder Format ungueltig")
    if row["version"] != "1":
        raise ValueError("Unbekannte Formatversion")
    if date.fromisoformat(row["pruefdatum"]).isoformat() != row["pruefdatum"]:
        raise ValueError("Datum muss YYYY-MM-DD entsprechen")
    if row["ergebnis"] not in {"GEEIGNET", "UNGEEIGNET", "OFFEN"}:
        raise ValueError("Ungueltiger Eignungsstatus")
    if row["schadstoffstatus"] not in {"UNBEDENKLICH", "BELASTET", "UNGEKLAERT"}:
        raise ValueError("Ungueltiger Schadstoffstatus")
    db.execute("""INSERT INTO pruefung
        (material_id, pruefdatum, ergebnis, schadstoffstatus, pruefer)
        VALUES (?, ?, ?, ?, ?)""",
        (int(row["material_id"]), row["pruefdatum"], row["ergebnis"],
         row["schadstoffstatus"], row["pruefer"]))

original_hash = hashlib.sha256(source.read_bytes()).hexdigest()
with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original, closing(sqlite3.connect(":memory:")) as db:
    original.backup(db)
    db.execute("PRAGMA foreign_keys=ON")
    require(db.execute("PRAGMA foreign_keys").fetchone() == (1,), "Foreign keys disabled")
    schema = db.execute("SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY type,name").fetchall()
    # Principle 1: a transfer keeps the original material identity and provenance.
    provenance_sql = """SELECT m.material_id, p.projekt_id, g.gebaeude_id
        FROM materialposition m JOIN rueckbauprojekt p ON p.projekt_id=m.projekt_id
        JOIN gebaeude g ON g.gebaeude_id=p.gebaeude_id WHERE m.material_id=102"""
    provenance = db.execute(provenance_sql).fetchone()
    require(provenance is not None, "Missing baseline charge")
    with db:
        db.execute("INSERT INTO region VALUES (2,'Westschweiz')")
        db.execute("INSERT INTO lager VALUES (2,2,'Regionallager West')")
        db.execute("INSERT INTO lagerplatz VALUES (3,2,'W-01')")
        db.execute("""INSERT INTO lagerbewegung
            (material_id,von_platz_id,nach_platz_id,datum,menge,bewegungstyp)
            VALUES (102,2,3,'2026-11-08',10,'UMLAGERUNG')""")
    require(db.execute(provenance_sql).fetchone() == provenance, "Provenance changed")
    stocks = db.execute("""SELECT lp.platzcode,
        SUM(CASE WHEN b.nach_platz_id=lp.lagerplatz_id THEN b.menge ELSE -b.menge END)
        FROM lagerplatz lp JOIN lagerbewegung b
        ON lp.lagerplatz_id=b.nach_platz_id OR lp.lagerplatz_id=b.von_platz_id
        WHERE b.material_id=102 GROUP BY lp.platzcode ORDER BY lp.platzcode""").fetchall()
    require(stocks == [("B-01",365),("W-01",10)], "Unexpected transfer balances")
    print("PASS | Principle 1: material ID and provenance unchanged:", provenance)
    print("PASS | Transfer:", stocks)
    try:
        with db:
            db.execute("""INSERT INTO materialposition
                SELECT * FROM materialposition WHERE material_id=102""")
    except sqlite3.IntegrityError as error:
        require("materialposition.material_id" in str(error), str(error))
        print("PASS | Duplicate material ID rejected:", error)
    else:
        raise AssertionError("Duplicate material ID accepted")

    # Principle 2: identical import logic for all three fictional partners.
    reader = csv.DictReader(io.StringIO(fixture))
    require(tuple(reader.fieldnames or ()) == fields, "Invalid CSV header")
    count = db.execute("SELECT COUNT(*) FROM pruefung").fetchone()[0]
    outcomes = []
    for row in reader:
        try:
            with db:
                import_record(db, row)
            outcomes.append("accepted")
            print("PASS |", row["pruefer"], "accepted")
        except (ValueError, sqlite3.IntegrityError) as error:
            outcome = "unknown ID" if isinstance(error, sqlite3.IntegrityError) and "FOREIGN KEY" in str(error) else "missing field" if isinstance(error, ValueError) and "Pflichtfeld" in str(error) else "unexpected error"
            outcomes.append(outcome)
            print("PASS |" if outcome != "unexpected error" else "FAIL |", row["pruefer"], "rejected:", error)
    require(outcomes == ["accepted", "unknown ID", "missing field"], str(outcomes))
    require(db.execute("SELECT COUNT(*) FROM pruefung").fetchone()[0] == count + 1, "Wrong imported record count")
    # Additional negative cases use the same import contract, not partner-specific code.
    valid = dict(zip(fields, ("1","102","2026-11-09","GEEIGNET","UNBEDENKLICH","Test")))
    for field, value in (("version","2"),("pruefdatum","2026-02-30"),
                         ("pruefdatum","20261109"),("ergebnis","UNKNOWN"),
                         ("schadstoffstatus","UNKNOWN")):
        try:
            with db:
                import_record(db, dict(valid, **{field:value}))
        except ValueError:
            print("PASS | Invalid interface field rejected:", field, value)
        else:
            raise AssertionError(f"Invalid {field} accepted: {value}")
    require(db.execute("SELECT COUNT(*) FROM pruefung").fetchone()[0] == count + 1, "Invalid records changed database")
    print(f"PASS | Synthetic import rate: {outcomes.count('accepted')}/{len(outcomes)} = {100*outcomes.count('accepted')/len(outcomes):.1f}%")
    require(db.execute("SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY type,name").fetchall() == schema, "Schema changed")
    require(db.execute("PRAGMA integrity_check").fetchone() == ("ok",), "Integrity failure")
    require(db.execute("PRAGMA foreign_key_check").fetchall() == [], "Foreign key errors")
require(hashlib.sha256(source.read_bytes()).hexdigest() == original_hash, "Source file changed")
print("PASS | Schema, integrity, foreign keys and original file verified.")
print("Scope: synthetic functional test, not a real partner pilot.")
