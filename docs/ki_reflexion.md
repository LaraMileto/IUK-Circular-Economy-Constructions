# Aufgabe 7 – Kritische KI-Reflexion (bestätigte Angaben)

Grundlage: *Cases IKT HS2026*, Case C, Aufgabe 7a–d (S. 8). Dieser Text ergänzt die Folien 30–33 und die separate KI-Deklaration. Die Angaben zu den eigenständig getroffenen Entscheidungen und den persönlich angewandten Prüfkriterien wurden vom Projektverantwortlichen bestätigt.

## 7a – Wo KI eingesetzt beziehungsweise bewusst nicht eingesetzt wurde

**Mit KI-Unterstützung:** Ideen und Modellierungsalternativen, technische Umsetzung mit SQL/Python, synthetische Testdaten, Testentwürfe und Fehlerkorrektur, Dokumentation sowie sprachliche und visuelle Überarbeitung der Präsentation. KI wurde eingesetzt, um Varianten zu entwickeln, die Umsetzung zu beschleunigen und auf mögliche Inkonsistenzen hinzuweisen. Die gelieferten Resultate wurden nicht automatisch als richtig angenommen.

**Bewusst eigenständig:** Verständnis und Interpretation des Case-Auftrags, Bewertung der Lösungsalternativen, Entscheidung für die eingesetzten Modelle, Auswahl der drei Geschäftsprozesse, Festlegung der fünf exemplarischen Geschäftsvorfälle und Auswahl der zwei SQL-Auswertungen. Diese Schritte bestimmen, welches betriebswirtschaftliche Problem die technische Lösung überhaupt abbildet; die Verantwortung dafür sollte nicht an ein generatives Modell abgegeben werden.

## 7b – Konkreter falscher KI-Vorschlag

Ein tatsächlich aufgetretener Vorschlag bestand darin, **Käufer** und **Verkaufsdatum** unmittelbar bei einer Materialcharge zu speichern. Dies wäre für einen vollständigen Verkauf an genau einen Käufer denkbar, aber unzureichend für den Case: Eine Charge mit 500 Backsteinen kann in mehreren Teilmengen und zu unterschiedlichen Zeitpunkten an verschiedene Kunden verkauft werden. Die Datenstruktur könnte diese Historie nicht korrekt darstellen; es drohten Wiederholungen oder Informationsverluste.

**Korrektur:** Materialidentität und Herkunft werden in `materialposition` geführt. Transaktionsdaten werden in `verkauf` und `verkaufsposition` separat gespeichert. Beziehungen und Schlüssel ermöglichen mehrere Teilverkäufe derselben Charge, ohne deren Identität oder Rückverfolgbarkeit zu verlieren. Der Projektverantwortliche hat das ursprüngliche Fehlbeispiel persönlich bestätigt. Ein wortgetreuer ursprünglicher KI-Prompt ist hier nicht dokumentiert und wird nicht erfunden.

## 7c – Mit Vorlesungswissen geprüfte Qualität

- **EPK-Regeln:** Ereignis/Funktion, plausible Prozessabfolge und sinnvolle Konnektoren.
- **ER-Modell:** Kardinalitäten, Primär-/Fremdschlüssel und Konsistenz zwischen konzeptionellem Modell und SQLite.
- **Bestandsführung:** physischer Bestand, offene Reservierungen und frei verfügbare Menge werden getrennt berechnet. Beispiel Backsteincharge: `500 - 100 - 25 = 375` physisch; `150 - 100 = 50` offen reserviert; `375 - 50 = 325` frei.
- **SQL-Auswertungen:** Abfrageergebnisse anhand nachvollziehbarer, unabhängig berechneter Sollwerte geprüft.
- **Automatisierte Tests:** Für die technische Überarbeitung liegen lokal 43 bestandene Regressionstests und zusätzliche funktionale Validierungen vor (siehe `docs/runtime_validation.md`). Diese Tests sind ergänzende technische Evidenz und kein Ersatz für die persönlich bestätigte fachliche Prüfung.

## 7d – Eigenständige Gestaltungsentscheidungen

1. **Hybrides Tracking:** Einzelkomponenten wie Fenster werden individuell erfasst; homogene Backsteine können als Charge mit Teilmengen geführt werden. Begründung: Rückverfolgbarkeit und praktikabler Erfassungsaufwand in Einklang bringen.
2. **Frühe Reservierungen:** Geeignete Materialien können vor ihrem tatsächlichen Lagereingang reserviert werden. Begründung: Nachfrage und Ausbauplanung frühzeitig aufeinander abstimmen; planbare und physisch vorhandene Menge bleiben getrennt.
3. **Prototyp-Umfang:** Konzentration auf die im Case nachweisbaren Abläufe und Regeln, ohne eine produktive Plattform vorzutäuschen.
4. **Auswahl der Modelle, Prozesse und Analysen:** Drei relevante EPKs, fünf anschauliche Geschäftsvorfälle und zwei SQL-Auswertungen für regionale Nachfrage und Lagerentwicklung wurden bewusst festgelegt.

**Wichtige Abgrenzung:** Dass diese inhaltlichen Entscheidungen eigenständig getroffen wurden, bedeutet nicht, dass deren technische Umsetzung ohne KI entstanden ist. Die KI-Deklaration nennt insbesondere die Unterstützung bei Datenmodell, SQL, Tests, Dokumentation und Präsentation.

## KI-Deklaration und Abgabe

Die separate Präsentationsfolie 34 führt nach Bestätigung folgende Hilfsmittel auf:
- **DeepL Translator:** Übersetzung von Präsentationstexten.
- **Grammarly:** sprachliche Korrektur von Projekttexten und Dokumentation.
- **ChatGPT (OpenAI):** Ideen, Modellierungsalternativen, SQL/Python, Testdaten, Tests, Fehlerkorrektur, Dokumentation sowie sprachliche und visuelle Überarbeitung; betrifft die Aufgaben 1–7 und die eingereichten Artefakte.

Die Deklaration der Nutzung folgt der bestätigten Selbstauskunft. Die formale Übereinstimmung mit sämtlichen separaten HSG-Vorgaben ist zusätzlich zu prüfen. Die PowerPoint-Folie 34 ist in der aktuellen Arbeitsdatei verborgen und muss für die geforderte Einreichung beziehungsweise Sichtbarkeit passend behandelt werden.
