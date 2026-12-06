"""Quick assertions for the demo data and integrity rules (no external packages)."""
from pathlib import Path
import sqlite3

path = Path(__file__).resolve().parent / 'zweitbau.sqlite'
with sqlite3.connect(path) as conn:
    conn.execute('PRAGMA foreign_keys=ON')
    assert conn.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    assert conn.execute('PRAGMA foreign_key_check').fetchall() == []
    assert conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0] == 14
    rows = conn.execute('SELECT material_id, physischer_bestand, offen_reserviert, frei_verfuegbar FROM v_verfuegbarkeit ORDER BY material_id').fetchall()
    assert rows == [(101,0.0,0,0.0),(102,375.0,50.0,325.0)], rows
    assert conn.execute('SELECT COUNT(*) FROM reservierung').fetchone()[0] == 2
    assert conn.execute('SELECT COUNT(*) FROM verkauf').fetchone()[0] == 2
    assert conn.execute('SELECT COUNT(*) FROM verwertung').fetchone()[0] == 1
    for sql, args in [
        ('INSERT INTO reservierungsposition VALUES (3,2,102,400)', ()),
        ("INSERT INTO lagerbewegung (material_id,von_platz_id,datum,menge,bewegungstyp,verwertung_id) VALUES (102,2,'2026-11-06',350,'AUSLAGERUNG',1)",()),
    ]:
        try:
            conn.execute(sql,args)
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError('Expected rule to reject invalid transaction: '+sql)
        conn.rollback()
print('ALL TESTS PASSED: 14 tables, 5 cases, quantities, keys, rule enforcement')


def expect_rejection(connection, sql, reason, parameters=()):
    try:
        connection.execute(sql, parameters)
    except sqlite3.IntegrityError as error:
        assert reason in str(error), error
    else:
        raise AssertionError(f'Expected rejection: {reason}')


# Exercise the new rules on an in-memory copy. The five business cases on disk
# remain the hand-in fixture.
with sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True) as source, sqlite3.connect(':memory:') as demo:
    source.backup(demo)
    demo.execute('PRAGMA foreign_keys=ON')
    demo.execute("INSERT INTO materialposition VALUES (103,1,'CHARGE','Backsteine',NULL,'GUT',1975,500,'Stueck',NULL,NULL)")
    demo.execute("INSERT INTO pruefung VALUES (10,103,'2026-10-20','GEEIGNET','UNBEDENKLICH','Test')")
    demo.execute("INSERT INTO pruefung VALUES (11,103,'2026-10-21','UNGEEIGNET','BELASTET','Test')")
    demo.execute("INSERT INTO reservierung VALUES (10,2,'2026-10-22','AKTIV')")
    expect_rejection(demo, 'INSERT INTO reservierungsposition VALUES (10,10,103,150)', 'nicht fuer Reservierung freigegeben')
    # Same-day reinspection: the higher inspection ID wins.
    demo.execute("INSERT INTO pruefung VALUES (12,103,'2026-10-21','GEEIGNET','UNBEDENKLICH','Test')")
    demo.execute("INSERT INTO reservierungsposition VALUES (10,10,103,150)")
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
    expect_rejection(demo, 'INSERT INTO reservierungsposition VALUES (11,11,103,1)', 'uebersteigt verfuegbaren Bestand')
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
    demo.execute("INSERT INTO reservierungsposition VALUES (11,11,103,30)")

    whole_item_cases = (
        'INSERT INTO reservierungsposition VALUES (12,11,101,0.5)',
        'INSERT INTO verkaufsposition VALUES (11,10,101,NULL,0.5)',
        "INSERT INTO lagerbewegung VALUES (13,101,NULL,1,'2026-11-07',0.5,'EINLAGERUNG',NULL,NULL)",
        "INSERT INTO verwertung VALUES (11,101,1,'2026-11-07','WIEDERVERWENDUNG',0.5,'Testprojekt','Beleg')",
        'UPDATE verkaufsposition SET menge=0.5 WHERE verk_position_id=1',
    )
    for statement in whole_item_cases:
        expect_rejection(demo, statement, 'genau einem Stueck')

    for evidence in (None, ' \t\n'):
        expect_rejection(demo, reuse, 'wiederverwendung_mit_verkauf_und_nachweis', (11, 102, 2, 25, evidence))
    expect_rejection(demo, reuse, 'wiederverwendung_mit_verkauf_und_nachweis', (11, 102, None, 25, 'Beleg'))
    expect_rejection(demo, reuse, 'passende uebergebene Verkaufsposition', (11, 103, 2, 25, 'Beleg'))
    expect_rejection(demo, reuse, 'uebersteigt uebergebene Menge', (11, 102, 2, 101, 'Beleg'))
    demo.execute(reuse, (11, 102, 2, 60, 'Beleg A'))
    expect_rejection(demo, reuse, 'uebersteigt uebergebene Menge', (12, 102, 2, 41, 'Beleg B'))
    demo.execute(reuse, (12, 102, 2, 40, 'Beleg B'))
    expect_rejection(demo, 'UPDATE verwertung SET menge=41 WHERE verwertung_id=12', 'uebersteigt uebergebene Menge')
    assert demo.execute('SELECT SUM(menge) FROM verwertung WHERE verk_position_id=2').fetchone() == (100,)
    assert demo.execute('PRAGMA foreign_key_check').fetchall() == []
    assert demo.execute('PRAGMA integrity_check').fetchone() == ('ok',)

print('STEP 2 PASSED: latest inspection, partial receipt, whole items and independently evidenced reuse')
