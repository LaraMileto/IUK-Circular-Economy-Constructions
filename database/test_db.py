"""Rebuild and verify the Zweitbau demonstration using only Python's standard library."""
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory


folder = Path(__file__).resolve().parent
path = folder / 'zweitbau.sqlite'
availability_query = """
    SELECT material_id, physischer_bestand, offen_reserviert, frei_verfuegbar
    FROM v_verfuegbarkeit ORDER BY material_id
"""
expected_availability = [(101, 0, 0, 0), (102, 375, 50, 325)]


def query_results(connection, script):
    statement = ''
    results = []
    for line in (folder / script).read_text(encoding='utf-8').splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            cursor = connection.execute(statement)
            if cursor.description is not None:
                results.append(cursor.fetchall())
            statement = ''
    assert not statement.strip(), f'Incomplete SQL statement in {script}'
    return results


def verify_demo(connection):
    integrity, foreign_keys, stock, transactions, audit = query_results(connection, '04_proofs.sql')
    assert integrity == [('ok',)], integrity
    assert foreign_keys == [], foreign_keys
    assert [(row[0], *row[2:]) for row in stock] == expected_availability, stock
    assert [(row[0].split(':', 1)[0], *row[2:]) for row in transactions] == [
        ('GV1', 101, 1), ('GV2', 102, 150), ('GV3', 101, 1),
        ('GV4', 102, 100), ('GV5', 102, 25),
    ], transactions
    assert audit == [('Unmatched sale lines', 0), ('Unmatched disposals', 0)], audit
    assert connection.execute("""
        SELECT l.platzcode, b.menge FROM lagerbewegung AS b
        JOIN lagerplatz AS l ON l.lagerplatz_id=b.von_platz_id
        JOIN verwertung AS v ON v.verwertung_id=b.verwertung_id
        WHERE v.verwertung_id=1 AND b.material_id=102 AND b.bewegungstyp='AUSLAGERUNG'
    """).fetchall() == [('B-01', 25)]
    assert connection.execute("""
        SELECT COUNT(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'
    """).fetchone() == (14,)
    sales, inventory = query_results(connection, '05_SQL_analyses.sql')
    assert sales == [
        ('2026-11', 'Ostschweiz', 'Backsteine', 'Stueck', 100, 1, None),
        ('2026-11', 'Ostschweiz', 'Fenster', 'Stueck', 1, 1, None),
        ('AKTUELL', 'Ostschweiz', 'Backsteine', 'Stueck', None, None, 50),
    ], sales
    assert inventory == [
        ('2026-10','Ostschweiz','Regionallager Ost','Backsteine','Stueck',500,0,0,0,0,500,500,1),
        ('2026-10','Ostschweiz','Regionallager Ost','Fenster','Stueck',1,0,0,0,0,1,1,1),
        ('2026-11','Ostschweiz','Regionallager Ost','Backsteine','Stueck',0,100,25,0,0,-125,375,2),
        ('2026-11','Ostschweiz','Regionallager Ost','Fenster','Stueck',0,1,0,0,0,-1,0,1),
    ], inventory


def expect_rejection(connection, sql, reason, parameters=()):
    previous = list(connection.iterdump())
    try:
        connection.execute(sql, parameters)
    except sqlite3.IntegrityError as error:
        assert reason in str(error), error
    else:
        raise AssertionError(f'Expected rejection: {reason}')
    assert list(connection.iterdump()) == previous, f'Failed statement changed data: {reason}'


def verify_disposal_boundary(connection):
    before = list(connection.iterdump())
    insert_disposal = """INSERT INTO verwertung
        VALUES (2,102,NULL,'2026-11-06','ENTSORGUNG',?,'Testbetrieb','Grenztest')"""
    insert_outbound = """INSERT INTO lagerbewegung
        (material_id,von_platz_id,datum,menge,bewegungstyp,verwertung_id)
        VALUES (102,2,'2026-11-06',?,'AUSLAGERUNG',2)"""
    reason = 'Entsorgung wuerde reservierten Bestand verbrauchen'
    for quantity in (325, 326):
        connection.execute('SAVEPOINT disposal_test')
        try:
            connection.execute(insert_disposal, (quantity,))
            if quantity == 325:
                connection.execute(insert_outbound, (quantity,))
                assert connection.execute(availability_query).fetchall() == [
                    (101, 0, 0, 0), (102, 50, 50, 0),
                ]
            else:
                expect_rejection(connection, insert_outbound, reason, (quantity,))
        finally:
            connection.execute('ROLLBACK TO disposal_test')
            connection.execute('RELEASE disposal_test')
        assert list(connection.iterdump()) == before
    assert connection.execute(availability_query).fetchall() == expected_availability
    print(f'GV5: 25 accepted at B-01. Boundary: 325 accepted, 326 rejected ({reason}).')
    print('After rollback: 375 physical, 50 reserved, 325 free.')


with TemporaryDirectory(prefix='zweitbau-verify-') as work:
    build_dir = Path(work) / 'database'
    shutil.copytree(folder, build_dir, ignore=shutil.ignore_patterns('*.sqlite', '*.sqlite-*', '__pycache__'))
    subprocess.run([sys.executable, str(build_dir / 'build_db.py')], check=True)
    with closing(sqlite3.connect(build_dir / path.name)) as rebuilt, closing(
        sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True)
    ) as shipped, closing(sqlite3.connect(':memory:')) as baseline:
        verify_demo(rebuilt)
        verify_demo(shipped)
        assert list(rebuilt.iterdump()) == list(shipped.iterdump()), 'Shipped database differs from rebuilt data'
        shipped.backup(baseline)
        baseline.execute('PRAGMA foreign_keys=ON')
        verify_disposal_boundary(baseline)
print('PASS: scratch rebuild and shipped database agree. Five business cases and two SQL reports verified.')


# Exercise the Step 2 rules on an in-memory copy. The five business cases on disk
# remain the hand-in fixture.
with sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True) as source, sqlite3.connect(':memory:') as demo:
    source.backup(demo)
    demo.execute('PRAGMA foreign_keys=ON')
    demo.execute("INSERT INTO materialposition VALUES (103,1,'CHARGE','Backsteine',NULL,'GUT',1975,500,'Stueck',NULL,NULL)")
    demo.execute("INSERT INTO pruefung VALUES (10,103,'2026-10-20','GEEIGNET','UNBEDENKLICH','Test')")
    demo.execute("INSERT INTO pruefung VALUES (11,103,'2026-10-21','UNGEEIGNET','BELASTET','Test')")
    demo.execute("INSERT INTO reservierung VALUES (10,2,'2026-10-22','AKTIV')")
    expect_rejection(demo, 'INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (10,10,103,150)', 'nicht fuer Reservierung freigegeben')
    # Same-day reinspection: the higher inspection ID wins.
    demo.execute("INSERT INTO pruefung VALUES (12,103,'2026-10-21','GEEIGNET','UNBEDENKLICH','Test')")
    demo.execute("INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (10,10,103,150)")
    demo.execute("INSERT INTO verkauf VALUES (10,2,'2026-10-23')")
    expect_rejection(demo, 'INSERT INTO verkaufsposition VALUES (10,10,103,10,100)', 'uebersteigt physischen Bestand')

    availability = '''
      SELECT anfangsmenge, physischer_bestand, offen_reserviert,
             frei_verfuegbar, ungedeckte_reservierungsmenge
      FROM v_verfuegbarkeit WHERE material_id=103
    '''
    assert demo.execute(availability).fetchone() == (500, 0, 150, 350, 0)
    demo.execute("INSERT INTO lagerbewegung VALUES (10,103,NULL,2,'2026-10-24',100,'EINLAGERUNG',NULL,NULL)")
    assert demo.execute(availability).fetchone() == (500, 100, 150, 0, 50)
    demo.execute("INSERT INTO reservierung VALUES (11,2,'2026-10-24','AKTIV')")
    expect_rejection(demo, 'INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (11,11,103,1)', 'uebersteigt verfuegbaren Bestand')
    demo.execute("INSERT INTO pruefung VALUES (13,103,'2026-10-25','OFFEN','UNGEKLAERT','Test')")
    expect_rejection(demo, 'INSERT INTO verkaufsposition VALUES (10,10,103,10,100)', 'nicht fuer Verkauf freigegeben')
    demo.execute("INSERT INTO pruefung VALUES (14,103,'2026-10-26','GEEIGNET','UNBEDENKLICH','Test')")
    demo.execute("INSERT INTO verkaufsposition VALUES (10,10,103,10,100)")

    reuse = "INSERT INTO verwertung VALUES (?, ?, ?, '2026-11-07', 'WIEDERVERWENDUNG', ?, 'Testprojekt', ?)"
    expect_rejection(demo, reuse, 'passende uebergebene Verkaufsposition', (10, 103, 10, 50, 'Beleg'))
    demo.execute("INSERT INTO lagerbewegung VALUES (11,103,2,NULL,'2026-10-26',100,'AUSLAGERUNG',10,NULL)")
    assert demo.execute(availability).fetchone() == (500, 0, 50, 0, 50)
    demo.execute("INSERT INTO lagerbewegung VALUES (12,103,NULL,2,'2026-10-27',80,'EINLAGERUNG',NULL,NULL)")
    assert demo.execute(availability).fetchone() == (500, 80, 50, 30, 0)
    demo.execute("INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (11,11,103,30)")

    whole_item_cases = (
        'INSERT INTO reservierungsposition (res_position_id,reservierung_id,material_id,menge) VALUES (12,11,101,0.5)',
        'INSERT INTO verkaufsposition VALUES (11,10,101,NULL,0.5)',
        "INSERT INTO lagerbewegung VALUES (13,101,NULL,1,'2026-11-07',0.5,'EINLAGERUNG',NULL,NULL)",
        "INSERT INTO verwertung VALUES (11,101,1,'2026-11-07','WIEDERVERWENDUNG',0.5,'Testprojekt','Beleg')",
    )
    for statement in whole_item_cases:
        expect_rejection(demo, statement, 'genau einem Stueck')

    expect_rejection(demo, 'UPDATE verkaufsposition SET menge=0.5 WHERE verk_position_id=1', 'Gebuchte Geschaeftsvorfaelle sind unveraenderlich')

    for evidence in (None, ' \t\n'):
        expect_rejection(demo, reuse, 'wiederverwendung_mit_verkauf_und_nachweis', (11, 102, 2, 25, evidence))
    expect_rejection(demo, reuse, 'wiederverwendung_mit_verkauf_und_nachweis', (11, 102, None, 25, 'Beleg'))
    expect_rejection(demo, reuse, 'passende uebergebene Verkaufsposition', (11, 103, 2, 25, 'Beleg'))
    expect_rejection(demo, reuse, 'uebersteigt uebergebene Menge', (11, 102, 2, 101, 'Beleg'))
    demo.execute(reuse, (11, 102, 2, 60, 'Beleg A'))
    expect_rejection(demo, reuse, 'uebersteigt uebergebene Menge', (12, 102, 2, 41, 'Beleg B'))
    demo.execute(reuse, (12, 102, 2, 40, 'Beleg B'))
    expect_rejection(demo, 'UPDATE verwertung SET menge=41 WHERE verwertung_id=12', 'Gebuchte Geschaeftsvorfaelle sind unveraenderlich')
    assert demo.execute('SELECT SUM(menge) FROM verwertung WHERE verk_position_id=2').fetchone() == (100,)
    assert demo.execute('PRAGMA foreign_key_check').fetchall() == []
    assert demo.execute('PRAGMA integrity_check').fetchone() == ('ok',)

print('STEP 2 PASSED: latest inspection, partial receipt, whole items and independently evidenced reuse')
