# Aufgabe 3 – Relationales ER-Modell und Integritätsregeln

Referenz: database/01_schema.sql und diagrams/ER_diagram/ER_model_detailed.dot auf improvement/final.
Statischer Abgleich: 14 Tabellen, 70 Attribute, 14 Primärschlüssel und 20 Fremdschlüssel. Alle Attributnamen und FK-Endpunkte stimmen überein. Keine Aussage über ausgeführte Datenbanktests.

## Modellierung
- Gebäude → Rückbauprojekt → Materialposition: Herkunft bleibt unabhängig von Lagerort und Verkauf nachvollziehbar.
- Materialposition → Prüfung: mehrere Befunde möglich; jüngster Befund (Datum, ID) bestimmt Freigabe.
- Region → Kunde und Region → Lager: jeweils genau eine Region pro Kind, 0..n Kinder pro Region. Kundenregion und Lagerregion sind verschiedene Auswertungsdimensionen.
- Reservierung und Verkauf: Kopf/Position trennt Kunden- und Belegdaten von Material und Menge. Eine Verkaufsposition kann optional einer Reservierungsposition zugeordnet sein; mehrere Teilverkäufe sind möglich.
- Lagerbewegung: zwei getrennte optionale Rollen für Lagerplatz (Quelle/Ziel). Einlagerung nur Ziel, Umlagerung beide, Auslagerung nur Quelle.
- Verwertung: Wiederverwendung benötigt Verkaufsposition, Entsorgung darf keine referenzieren. Beide benötigen einen nichtleeren Nachweis. TEXT ? beschreibt die Spaltendeklaration, nicht die effektiv erlaubten Werte.
- Auslagerung referenziert genau eine Verkaufsposition oder Entsorgung. Je Referenz maximal ein Abgang (partielle eindeutige Indizes). Die fachlich erforderliche Existenz eines Abgangs wird durch gemeinsamen Buchungsworkflow und Kontrollsicht geprüft, nicht durch den FK allein.
- Kopf/Position: 0..n auf Kindseite ist die technisch erlaubte Kardinalität; fachlich vollständige Belege benötigen mindestens eine Position.
- Wunschlieferdatum ist optional je Reservierungsposition, kein garantierter Liefertermin.

## Fachregeln ausserhalb der reinen Kardinalitäten
| Regel | Umsetzung |
|---|---|
| Einzelbauteil: Menge 1, Einheit Stueck; homogene Charge: Teilmengen möglich | CHECK und Mengentrigger; Homogenität fachlich prüfen |
| Stückmengen ganzzahlig | Trigger, REAL bleibt für kontinuierliche Einheiten |
| Positive Mengen | CHECK |
| Keine doppelte Materialposition je Reservierung | UNIQUE(reservierung_id, material_id) |
| Lagerplatzcode je Lager eindeutig | UNIQUE(lager_id, platzcode) |
| Nachweis bei bestätigter Verwertung | CHECK; Echtheit fachlich prüfen |
| Freigabe, verfügbare Mengen und Termin | Views und Trigger |
| Gebuchte Verkaufsposition, Lagerbewegung und Verwertung unveränderlich | UPDATE/DELETE-Trigger; Stornierungsworkflow ausserhalb des Prototyps |
| Physischer Bestand und freie Menge | Abgeleitete Views, keine redundanten Bestandsattribute |
| Vollständige Buchung | Transaktion im aufrufenden Workflow, v_buchungsabweichungen zur Kontrolle |

## Grenzen und Synchronisierung
Das konzeptionelle Modell bleibt als vereinfachte Übersicht erhalten. Die DOT-Datei ist der aktualisierte technische Modellstand; SVG, PNG und eingebettete Präsentationsgrafiken müssen noch abgeglichen bzw. neu exportiert werden. Laufzeitvalidierung steht aus. Keine zusätzlichen Entitäten nur zur Darstellung von Triggern oder Views.

## Ergänzung: Reservierungsintegrität
- Mengenänderungen nur bei aktiver Reservierung; Erhöhung nur bei Freigabe und ausreichender zusätzlicher Verfügbarkeit, Reduktion nicht unter bereits verkaufte Menge.
- Identität der Reservierungsposition und Kunde nach Erfassung von Positionen bleiben unverändert; Positionen werden nicht gelöscht.
- ERLEDIGT setzt mindestens eine Position und vollständige physische Übergabe aller Positionen voraus.
- STORNIERT gibt offene Verpflichtungen auf Kopfebene frei, ohne gebuchte Verkäufe zu löschen. Keine Reaktivierung terminaler Status.
- Rollback offener Buchungen im aufrufenden Workflow; historische Korrekturbuchungen ausserhalb des Umfangs.
- Umsetzung durch Trigger, keine zusätzlichen Entitäten, Attribute oder Fremdschlüssel. Lokaler Testnachweis siehe runtime_validation.md; exakter Remote-Abgleich ausstehend.
