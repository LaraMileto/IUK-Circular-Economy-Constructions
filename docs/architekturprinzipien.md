# Aufgabe 6 – Unternehmensarchitekturmanagement
Fallgrundlage: Aier & Müller, Cases IKT HS2026, Case C, S. 7–8. Zwei Rückbauprojekte pro Monat, ein Lager; Ziel drei Regionen mit eigenen Lagern innerhalb von vier Jahren. Die folgenden Prinzipien sind vorgeschlagene Gestaltungsregeln für Zweitbau, keine wörtlichen Vorlesungsdefinitionen.

## P1 Gemeinsame Datenbasis
Risiko: regionale Insellösungen erzeugen widersprüchliche Bestände, doppelte IDs und unterbrochene Herkunftsnachweise.
Prinzip: Materialidentität und gemeinsame Stammdaten systemweit eindeutig führen; Bewegungen statt neuer Materialidentitäten bei Standortwechsel.
Konsequenz: REGION–KUNDE/LAGER, zentrale Material-ID, FK, Bewegungsjournal, Kontrollsicht. P1/P2 liefern Daten für P3.
Verantwortung (Vorschlag): Datenverantwortliche für Stammdaten; Lagerleitung für Bewegungen.
Experiment: 07_partner_interface_validation.py, Transfer 10 Stück Charge 102 von B-01 nach W-01. Soll: Ost 365, West 10, Summe 375, Herkunft (102,1,1) unverändert; doppelte ID abgelehnt.
Grenze: eine SQLite-Instanz demonstriert logische Integration, keine verteilte Synchronisation oder Hochverfügbarkeit.

## P2 Standardisierte Schnittstellen
Risiko: heterogene Partnerformate und fehlende Pflichtfelder verursachen manuelle Nacharbeit oder falsche Freigaben.
Prinzip: externe Prüfdaten über einen versionierten, dokumentierten Datenvertrag mit Validierung und Fehlerbehandlung übernehmen.
Vertrag v1: version, material_id, pruefdatum (YYYY-MM-DD), ergebnis, schadstoffstatus, pruefer. Referenz auf vorhandenes Material; definierte Werte; fehlerhafte Zeilen zurückweisen. Zeilenweise Transaktion, keine Teilbuchung einer fehlerhaften Zeile.
Verantwortung (Vorschlag): Schnittstellenverantwortliche pflegen Vertrag und Versionen; Fachprüfer verantworten Befund.
Experiment: 07_partner_interface_validation.py. Drei ursprüngliche synthetische Partnerzeilen: eine gültig, unbekannte ID und fehlendes Feld abgelehnt. Fünf zusätzliche Negativfälle: unbekannte Version, ungültiges Kalenderdatum, kompaktes Datum, ungültiger Eignungs- und Schadstoffstatus. Soll: nur eine neue Prüfung; 3/3 ursprüngliche Entscheidungen und 5/5 zusätzliche Ablehnungen korrekt. 1/3 Annahmequote ist keine reale Partner-KPI.
Grenze: CSV-Prototyp, keine Authentifizierung, Signaturprüfung, Transportverschlüsselung, Wiederholungs-/Duplikatschutz oder echte Partneranbindung.

## P3 Modularität und Erweiterbarkeit
Risiko: standortspezifische Sonderlösungen führen zu wiederholten Schema- und Berichtsanpassungen.
Prinzip: standortunabhängige Kernlogik und konfigurierbare regionale Stammdaten; fachliche Verantwortlichkeiten für Material, Lager, Vertrieb und Berichte trennen.
Verantwortung (Vorschlag): Architekturverantwortliche prüfen Abweichungen; Geschäftsleitung genehmigt Standortkonfiguration.
Experiment: 06_architecture_validation.py. Region West, Lager, Platz, Kunde und Charge hinzufügen; 40 Eingang, 12 reserviert, 8 verkauft. Soll: 32 physisch, 4 offen, 28 frei; Ost 375/50/325 unverändert; 0 Schemaänderungen; beide unveränderten SQL-Abfragen liefern West-Zeilen. 08_growth_planning_validation.py ergänzt ein fiktives Szenario mit drei Regionen und 27 Projekten.
Grenze: Nachweis funktionaler Konfigurierbarkeit, nicht unabhängiger Deployment-Module, Performance, Parallelität oder produktiver Skalierbarkeit.

## EAM als laufende Steuerungsaufgabe
Vor Standortfreigabe: Datenverantwortung, Schnittstellenvertrag, Konfiguration, Integritäts- und Berichtstests prüfen. Abweichungen dokumentieren und durch Architekturverantwortliche bewerten lassen. Bei Wachstum zusätzlich Last-, Parallelitäts-, Wiederherstellungs- und Sicherheitsanforderungen prüfen. Rollen sind Vorschläge, keine bereits existierenden Stellen.
Alle Experimente verwenden isolierte Kopien der SQLite-Datei. Die Skripte wurden erfolgreich ausgeführt; die gespeicherten Prüfläufe befinden sich in `database/test_results/architecture_validation.txt`, `partner_interface_validation.txt` und `growth_planning_validation.txt`. Die bewusst konstruierten Eingaben und Sollwerte dienen der Mechanismusprüfung, nicht als unabhängige empirische Evidenz für Wirtschaftlichkeit, Marktnachfrage oder produktive Skalierbarkeit. Vor einem Rollout sind reale Partnerpiloten, Synchronisations- und Konflikttests sowie Last-, Parallelitäts- und Wiederherstellungstests erforderlich. Die dokumentierten Prüfläufe wurden für diese Textrevision nicht erneut ausgeführt.
