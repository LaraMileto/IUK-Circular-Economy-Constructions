# Aufgabe 5 – Managementinformation
Quelle: database/05_SQL_analyses.sql, 02_setup.sql, 03_five_transactions.sql; Case C S. 7–8.
## A1
Monatlicher gebuchter Absatz und aktuell offene aktive Reservierungen nach Kundenregion, Materialart und Einheit. Verkäufe je Reservierungsposition voraggregieren; offene Menge = max(Reservierungsmenge minus verkaufte Menge, 0). Keine historische Monatsendreservierung, keine Messung der Gesamtnachfrage. Anzahl Verkäufe je Gruppe nicht über Materialgruppen addieren. Kundenregion entspricht aktueller Stammdatenzuordnung.
Sollwerte: November 2026 Ostschweiz Fenster 1 Stück, Backsteine 100 Stück; AKTUELL Backsteine 50 Stück offen.
## A2
Physische Zu- und Abgänge, Umlagerungen und kumulierter Bestand nach Lagerregion, Lager, Materialart und Einheit. Bewegung in zwei Rollen aufteilen; interne Transfers saldieren sich unternehmensweit. Rekursiver Kalender trägt beobachtete Kombinationen bis zum letzten Bewegungsmonat fort. Letzter Monat kann unvollständig sein. Bewegungsanzahl nicht über Lager addieren, wenn Transfers beide berühren.
Sollwerte Backsteine Ost: Oktober Eingang 500, Bestand 500; November Verkauf 100, Entsorgung 25, Bestand 375. Frei verfügbar 325 ist eine andere Kennzahl (375 minus 50 offen reserviert).
## Managemententscheidung
A1 und A2 gemeinsam in P3 interpretieren. Vor Standortentscheidungen zusätzliche Daten zu abgelehnten Anfragen, Transportkosten, Lagerkapazität, Flächenbedarf, Personal, Margen und Investitionskosten erheben. Fiktive Daten demonstrieren Funktion, nicht Marktnachfrage oder Wirtschaftlichkeit.
## Datenqualität
Vor Berichtserstellung Buchungsabweichungen und ISO-Datumswerte prüfen. test_sql_analyses.py enthält Prüfungen der Originalabfragen und Sollwerte sowie Teilverkäufe, inaktive Monate und Umlagerung. Die Tests wurden erfolgreich ausgeführt (43/43 Regressionstests insgesamt; siehe database/test_results/regression_tests.txt). Vor der Berichtserstellung sind Buchungsabgleich und Datumsprüfungen gemäss dem Header von 05_SQL_analyses.sql durchzuführen: `python3 -m unittest discover -s database -p 'test_sql_analyses.py'`. Erst danach A1/A2 ausführen. Die Prüfungen sind keine automatisch erzwungene Berichtssperre; bei geänderten Daten sind die konkreten Berichtsdaten erneut zu prüfen. Gespeicherte Ergebnisse: database/test_results/sql_analysis_results.txt.
