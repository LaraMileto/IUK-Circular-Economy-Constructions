"""Aufgabe 5: deterministic six-month growth-planning scenario (fictional).
Run: python3 database/08_growth_planning_validation.py
Uses the submitted SQLite database read-only; all additions are in memory.
No forecast, real market demand, capacity utilisation or staffing estimate.
"""
from contextlib import closing
from pathlib import Path
import hashlib
import sqlite3

folder = Path(__file__).resolve().parent
source = folder / "zweitbau.sqlite"
# January to June 2027. Each fictional project supplies one 100-brick batch.
# Columns: East, West, Central project counts.
PLAN = [(1,0,1),(1,1,1),(2,1,1),(3,2,0),(3,2,1),(3,3,1)]
REGIONS = ("Ostschweiz","Westschweiz","Zentralschweiz")
WAREHOUSES = ("Regionallager Ost","Regionallager West","Regionallager Zentral")
PLACES = (2,3,4)
CUSTOMERS = (2,3,4)

def check(actual, expected, label):
    if actual != expected:
        raise AssertionError(f"{label}: expected {expected!r}, got {actual!r}")
    print(f"PASS | {label}: {actual}")

def schema(db):
    return db.execute("SELECT type,name,tbl_name,sql FROM sqlite_schema ORDER BY type,name").fetchall()

def reports(db):
    statement, result = "", []
    for line in (folder / "05_SQL_analyses.sql").read_text(encoding="utf-8").splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            cursor = db.execute(statement)
            if cursor.description:
                result.append(cursor.fetchall())
            statement = ""
    check(len(result), 2, "Two existing SQL analyses")
    if statement.strip():
        raise AssertionError("Incomplete SQL")
    return result

def insert(db, sql, args):
    return db.execute(sql, args).lastrowid

def movement(db, material, origin, destination, day, quantity, kind, sale=None, disposal=None):
    db.execute("""INSERT INTO lagerbewegung
        (material_id,von_platz_id,nach_platz_id,datum,menge,bewegungstyp,verk_position_id,verwertung_id)
        VALUES (?,?,?,?,?,?,?,?)""", (material,origin,destination,day,quantity,kind,sale,disposal))

def sale(db, material, customer, reservation, place, day, quantity):
    header = insert(db,"INSERT INTO verkauf(kunde_id,datum) VALUES (?,?)",(customer,day))
    line = insert(db,"""INSERT INTO verkaufsposition
        (verkauf_id,material_id,res_position_id,menge) VALUES (?,?,?,?)""",
        (header,material,reservation,quantity))
    movement(db,material,place,None,day,quantity,"AUSLAGERUNG",sale=line)

def project(db, month, region, serial, sold, split=False):
    prefix = f"2027-{month:02d}"
    building = insert(db,"INSERT INTO gebaeude(adresse,baujahr) VALUES (?,?)",
                      (f"Fiktives Objekt {serial}, {REGIONS[region]}",1975))
    pid = insert(db,"INSERT INTO rueckbauprojekt(gebaeude_id,startdatum,status) VALUES (?,?,?)",
                 (building,prefix+"-02","ABGESCHLOSSEN"))
    material = insert(db,"""INSERT INTO materialposition
        (projekt_id,erfassungsart,materialart,zustand,baujahr,anfangsmenge,einheit,ausbaudatum,erwartet_verfuegbar_ab)
        VALUES (?,'CHARGE','Backsteine','GUT',1975,100,'Stueck',?,?)""",
        (pid,prefix+"-05",prefix+"-08"))
    db.execute("""INSERT INTO pruefung(material_id,pruefdatum,ergebnis,schadstoffstatus,pruefer)
        VALUES (?,?,'GEEIGNET','UNBEDENKLICH','Fiktive Fachpruefung')""",(material,prefix+"-04"))
    # Reserve before arrival, then fulfil only part of the commitment.
    header = insert(db,"INSERT INTO reservierung(kunde_id,datum,status) VALUES (?,?,'AKTIV')",
                    (CUSTOMERS[region],prefix+"-06"))
    reservation = insert(db,"""INSERT INTO reservierungsposition
        (reservierung_id,material_id,menge) VALUES (?,?,?)""",(header,material,sold+5))
    movement(db,material,None,PLACES[region],prefix+"-08",100,"EINLAGERUNG")
    if split:
        sale(db,material,CUSTOMERS[region],reservation,PLACES[region],prefix+"-12",sold//2)
        sale(db,material,CUSTOMERS[region],reservation,PLACES[region],prefix+"-15",sold-sold//2)
    else:
        sale(db,material,CUSTOMERS[region],reservation,PLACES[region],prefix+"-15",sold)
    disposal = insert(db,"""INSERT INTO verwertung(material_id,datum,art,menge,ziel,nachweis)
        VALUES (?,?,'ENTSORGUNG',5,'Fiktiver Entsorger','Testbeleg')""",(material,prefix+"-20"))
    movement(db,material,PLACES[region],None,prefix+"-20",5,"AUSLAGERUNG",disposal=disposal)
    return material

digest = lambda: hashlib.sha256(source.read_bytes()).hexdigest()
original_hash = digest()
with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as original, closing(sqlite3.connect(":memory:")) as db:
    original.backup(db)
    db.execute("PRAGMA foreign_keys=ON")
    before = schema(db)
    check(db.execute("SELECT * FROM v_buchungsabweichungen").fetchall(), [], "Baseline booking reconciliation")
    check(db.execute("PRAGMA integrity_check").fetchone(),("ok",),"Baseline integrity")
    check(db.execute("PRAGMA foreign_key_check").fetchall(),[],"Baseline foreign keys")
    baseline_sales, baseline_stock = reports(db)
    with db:
        for i in (1,2):
            db.execute("INSERT INTO region VALUES (?,?)",(i+1,REGIONS[i]))
            db.execute("INSERT INTO lager VALUES (?,?,?)",(i+1,i+1,WAREHOUSES[i]))
            db.execute("INSERT INTO lagerplatz VALUES (?,?,?)",(PLACES[i],i+1,("W-01","Z-01")[i-1]))
            db.execute("INSERT INTO kunde VALUES (?,?,'HANDWERK',?)",(CUSTOMERS[i],f"Fiktiver Kunde {REGIONS[i]}",i+1))
        # A second place in East permits a within-warehouse transfer test.
        db.execute("INSERT INTO lagerplatz VALUES (5,1,'B-02')")
        serial = 0
        first_east = None
        for month, counts in enumerate(PLAN,1):
            for region, n in enumerate(counts):
                for j in range(n):
                    serial += 1
                    sold = (20,20+5*month,15)[region]
                    material = project(db,month,region,serial,sold,split=(month==1 and region==0 and j==0))
                    if month==1 and region==0 and j==0:
                        first_east = material
            if month==3:
                movement(db,first_east,2,3,"2027-03-24",10,"UMLAGERUNG")
                movement(db,first_east,2,5,"2027-03-25",5,"UMLAGERUNG")
        # A cancelled reservation must not enter current commitments.
        cancelled = insert(db,"INSERT INTO reservierung(kunde_id,datum,status) VALUES (2,'2027-06-24','AKTIV')",())
        db.execute("INSERT INTO reservierungsposition(reservierung_id,material_id,menge) VALUES (?,?,3)",(cancelled,first_east))
        db.execute("UPDATE reservierung SET status='STORNIERT' WHERE reservierung_id=?",(cancelled,))

    sales, stock = reports(db)
    check(db.execute("""SELECT substr(startdatum,1,7),COUNT(*) FROM rueckbauprojekt
        WHERE startdatum LIKE '2027-%' GROUP BY 1 ORDER BY 1""").fetchall(),
        [(f"2027-{i:02d}",sum(n)) for i,n in enumerate(PLAN,1)],"Projects per month")
    # Independently calculate the expected rows from the input plan, not from SQL tables.
    expected_sales = [r for r in baseline_sales if r[0] != "AKTUELL"]
    reservations = [50,0,0]
    expected_stock = [r for r in baseline_stock]
    # December has no activity; opening balances must carry forward.
    expected_stock.extend([
        ("2026-12",REGIONS[0],WAREHOUSES[0],"Backsteine","Stueck",0,0,0,0,0,0,375,0),
        ("2026-12",REGIONS[0],WAREHOUSES[0],"Fenster","Stueck",0,0,0,0,0,0,0,0)])
    balances = [375,0,0]
    seen = [True,False,False]
    for month, counts in enumerate(PLAN,1):
        period = f"2027-{month:02d}"
        for region,n in enumerate(counts):
            sold = n*(20,20+5*month,15)[region]
            extra_sale = int(month==1 and region==0)
            if n:
                expected_sales.append((period,REGIONS[region],"Backsteine","Stueck",sold,n+extra_sale,None))
                reservations[region] += 5*n
                seen[region] = True
            tin = (5 if region==0 else 10 if region==1 else 0) if month==3 else 0
            tout = 15 if month==3 and region==0 else 0
            transfer_count = (2 if region==0 else 1 if region==1 else 0) if month==3 else 0
            disposed = 5*n  # Physical disposal, NOT open reservations.
            net = 100*n-sold-disposed+tin-tout
            balances[region] += net
            if seen[region]:
                expected_stock.append((period,REGIONS[region],WAREHOUSES[region],"Backsteine","Stueck",
                    100*n,sold,disposed,tin,tout,net,balances[region],3*n+extra_sale+transfer_count))
        expected_stock.append((period,REGIONS[0],WAREHOUSES[0],"Fenster","Stueck",0,0,0,0,0,0,0,0))
    expected_sales.extend(("AKTUELL",REGIONS[i],"Backsteine","Stueck",None,None,reservations[i]) for i in range(3))
    check(sales, sorted(expected_sales,key=lambda r:r[:4]),"A1 all rows match independent expectations")
    check(stock, sorted(expected_stock,key=lambda r:r[:5]),"A2 all rows match independent expectations")
    check(db.execute("SELECT SUM(physischer_bestand) FROM v_lagerbestand WHERE materialart='Backsteine'").fetchone(),
          (sum(balances),),"Final physical stock reconciliation")
    check(db.execute("SELECT SUM(offen_reserviert) FROM v_verfuegbarkeit WHERE materialart='Backsteine'").fetchone(),
          (sum(reservations),),"Outstanding reservations reconciliation")
    check(schema(db),before,"Unchanged schema") if schema(db)!=before else print("PASS | Unchanged schema")
    check(db.execute("SELECT * FROM v_buchungsabweichungen").fetchall(), [], "Final booking reconciliation")
    check(db.execute("PRAGMA integrity_check").fetchone(),("ok",),"Final integrity")
    check(db.execute("PRAGMA foreign_key_check").fetchall(),[],"Final foreign keys")
    print("\nMANAGEMENT REPORT | fictional scenario, Jan-Jun 2027")
    print("A1 | month / region / material / unit / sales / orders / open reservations")
    for row in sales:
        if row[0]>="2027-01": print(*row,sep=" | ")
    print("\nA2 | month / region / warehouse / material / unit / receipt / sale / disposal / transfer in / transfer out / net / stock / movements")
    for row in stock:
        if row[0].startswith("2027") and row[3]=="Backsteine": print(*row,sep=" | ")
check(digest(),original_hash,"Original SQLite SHA-256 unchanged")
print("PASS | Growth planning scenario verified.")
print("Scope: fictional demonstration only; no real demand, cost, capacity or staffing forecast.")
