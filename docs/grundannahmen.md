# Aufgabe 1 – Fokus und Grundannahmen (Arbeitsstand)
Quelle: Aier & Müller, Cases IKT HS2026, Case C – Zweitbau, S. 7–8.
Diese Datei unterscheidet Fallvorgaben, Modellentscheidungen und Grenzen. Sie ist die Grundlage für die spätere Synchronisierung der bestehenden Präsentation, nicht deren Ersatz.

## Fallvorgaben
- Selektiver Rückbau, Katalogisierung (Art, Mass, Menge, Zustand, Baujahr, Schadstoffprüfung), Aufbereitung, Zwischenlagerung und Verkauf.
- Koordination externer Partner; bei grösseren Objekten Nachweis der Verwertungswege.
- Rückverfolgbarkeit vom Herkunftsobjekt bis zur Wiederverwendung oder Entsorgung als Kern des Angebots.
- Start mit zwei Projekten pro Monat und einem Lager; Ziel innerhalb von vier Jahren: drei Regionen mit eigenen Lagern.
- Drei exemplarische Prozesse, davon einer zur Managementinformation; ER-Modell, fünf Geschäftsvorfälle eines Prozesses, zwei SQL-Abfragen und drei Architekturprinzipien mit praktischer Wirkung (S. 7–8).

## Modellannahmen und Begründung

| ID | Annahme / Entscheidung | Begründung und Konsequenz | Bezug |
|---|---|---|---|
| G1 | Fokus auf Bauteilgewinnung und Einlagerung (P1), Reservierung/Verkauf/Verwertung (P2), Managementinformation (P3). | Deckt den zentralen Materiallebenszyklus und die Entwicklungsplanung exemplarisch ab. Finanzen, Versicherungen, Bewilligungen und vollständige Partnerkoordination sind nicht als eigene Subsysteme implementiert. | 1–6 |
| G2 | Individuell identifizierbare Bauteile erhalten Einzel-IDs; homogene Materialien können als Charge erfasst werden. | Chargen teilen Herkunft, relevante Eigenschaften und Prüfstatus. Abweichende Teilmengen müssen separat identifiziert werden; eine vollständige Chargenteilungsfunktion ist nicht implementiert. Rückverfolgung erfolgt bei Chargen auf Chargenebene, nicht pro Stein. | 2–5 |
| G3 | Stückmengen sind ganzzahlig; Einzelbauteile haben Menge eins. Andere Mengeneinheiten können kontinuierlich sein. | Verhindert fachlich unsinnige Bruchteile; Auswertungen trennen Einheiten. | 3–5 |
| G4 | Freigabe anhand der jüngsten erfassten Prüfung (Datum, dann ID). | Reservierung und Verkauf setzen Eignung und Unbedenklichkeit voraus; fachliche Beurteilung bleibt bei der zuständigen Rolle. | 2–4 |
| G5 | Anfangsmenge, planbare Menge, physischer Bestand und offene Reservierungen sind unterschiedliche Grössen. | Vor erster Einlagerung werden dokumentierte Verluste berücksichtigt; danach ist physischer Bestand die Grundlage neuer Zusagen. Bestehende Unterdeckung muss bearbeitet werden. | 2–5 |
| G6 | Wunschlieferdatum optional je Reservierungsposition. | Unterschiedliche Materialien können unterschiedliche Termine haben. Erwartete Verfügbarkeit ist keine Liefergarantie; spätere Terminänderungen erfordern Nachverfolgung. | 2–4 |
| G7 | Verwertung dokumentiert bestätigte Ereignisse mit Nachweis. Verkauf ist nicht automatisch Wiederverwendung. | Herkunft und Ziel bleiben verknüpft; Entsorgung vor Lagerzugang benötigt keinen Lagerabgang, danach grundsätzlich schon. Nachweisreferenz ersetzt keine Echtheitsprüfung. | 2–5 |
| G8 | Verkauf und Auslagerung bzw. Lagerentsorgung und Auslagerung werden gemeinsam gebucht. | Transaktion und Rollback im aufrufenden Workflow; Kontrollsicht erkennt fehlende Abgänge. Gebuchte Verkaufspositionen, Lagerbewegungen und Verwertungen sind unveränderlich; Korrekturworkflow nicht implementiert. | 2–6 |
| G9 | Kunden und Lager verwenden dieselbe regionale Stammdatenklassifikation. | Einheitliche Gruppierung; Kundenregion und Lagerregion bleiben unterschiedliche Dimensionen. Historische Auswertung nutzt die aktuelle Kundenregion. | 3–6 |
| G10 | SQLite als reproduzierbarer akademischer Prototyp; ISO-Datumsformat und chronologische Buchung als Workflowannahme. | Demonstriert relationale Integrität und SQL, nicht produktive Skalierbarkeit. Gleichzeitige Buchungen und gleichentags erfolgte Vorlagerentsorgung benötigen weitere Prüfung. | 4–6 |
| G11 | Alle Datensätze und Wachstumsszenarien sind fiktiv. | Fünf Geschäftsvorfälle aus P2 und sechsmonatiges Szenario dienen der Funktionsprüfung; keine Marktprognose oder Investitionsfreigabe. | 4–6 |

## Ergänzende Regeln zur Reservierung und Korrektur
- Mengenänderungen aktiver Reservierungspositionen dürfen bereits verkaufte Mengen nicht unterschreiten. Erhöhungen setzen Freigabe und zusätzliche verfügbare Menge voraus.
- Eine Reservierung wird erst abgeschlossen, wenn alle Positionen vollständig verkauft und übergeben wurden.
- Stornierungen erfolgen auf Ebene der gesamten Reservierung. Bereits verbuchte Verkäufe bleiben erhalten; positionsbezogene Teilstornierungen liegen ausserhalb des Prototypumfangs. Eine stornierte oder abgeschlossene Reservierung wird nicht reaktiviert.
- Fehlerhafte, noch nicht abgeschlossene Buchungen werden im aufrufenden Workflow zurückgesetzt. Bereits abgeschlossene Verkaufspositionen, Lagerbewegungen und Verwertungen bleiben unveränderlich; ein separates Storno- und Korrekturverfahren liegt ausserhalb des Prototypumfangs.

## Managementinformation
A1: gebuchte monatliche Verkäufe und aktuell offene Reservierungen nach Kundenregion, Materialart und Einheit. Keine Messung unbefriedigter Nachfrage.
A2: monatliche physische Lagerbewegungen und kumulierter Bestand nach Lagerregion, Lager, Materialart und Einheit. Keine direkte Messung von Kapazitätsauslastung oder Personalbedarf.
P3 verbindet beide Perspektiven und leitet weiteren Informationsbedarf ab.

## Prüf- und Synchronisierungsstatus
Die neuen Reservierungsregeln und Regressionstests befinden sich auf improvement/reservation-integrity. Ausführung und Neubau erfolgreich (51 Tests); Remote-Synchronisierung noch zu verifizieren. Buchungsabweichungen sind keine universelle Commit-Sperre.
