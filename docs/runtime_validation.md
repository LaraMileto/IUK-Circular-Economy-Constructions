# Laufzeitvalidierung – 9. Dezember 2026

Lokaler Test des hochgeladenen improvement/final ZIP, nach zwei Korrekturen in test_db.py (leere Auditliste und neue Fehlermeldung für Bruchteile).

- python build_db.py: erfolgreich; integrity_check ok, foreign_key_check leer.
- python test_db.py: erfolgreich; GV1–GV5, A1/A2, 325 Stück Entsorgung akzeptiert, 326 abgelehnt; Rollback 375/50/325.
- python -m unittest discover -p 'test_*.py': 43 Tests, OK (0.164 s).
- 06_architecture_validation.py: erfolgreich; West 32/4/28, Ost 375/50/325, 0 Schemaänderungen.
- 07_partner_interface_validation.py: erfolgreich; Transfer 365+10=375, Herkunft unverändert, 8 erwartete Schnittstellenentscheidungen.
- 08_growth_planning_validation.py: erfolgreich; 27 Projekte, A1/A2 alle Zeilen stimmen mit unabhängigen Sollwerten überein; 2220 physisch, 185 offen, 2035 frei.

SHA-256 der lokal neu erzeugten SQLite-Datei: 56863644200a9e18947fd3ff453259936ea42569a4d6f295dfae5895fa39910b.

Die lokale SQLite-Datei und neu erzeugte Logs müssen noch in GitHub übernommen werden. Keine Last-, Parallelitäts-, Sicherheits- oder Produktionsvalidierung. Fiktive Daten, keine Marktprognose.

## Ergänzung: Reservierungsintegrität, 12. Dezember 2026
Lokaler rekonstruierter Stand: 51 Regressionstests (43 bisherige + 8 neue), OK in 0.353 s. Der lokale Log bestätigt GV1–GV5, A1/A2, Entsorgungsgrenze 325/326 und Rollback. Die lokal erzeugte SQLite-Datei wurde erneut geöffnet: integrity_check ok, foreign_key_check leer; Charge 102: 375 physisch, 50 offen, 325 frei.

SHA-256 SQLite: `20f652213328bf1ad9abc563f70c3591bb3e175d9d7d4f0646ce3ff66683aefe`.
SHA-256 vollständiger lokaler Testlog: `f7a7c23c6e63626040079ec5d59255f6e3e6fe61705965615900078199adf13d`.

Die exakte Übereinstimmung mit dem aktuellen GitHub-Quellstand und der Upload der neuen Binärdatei stehen aus; der vollständige lokale Log liegt unter `database/test_results/reservation_regression_local.txt` (Git-Blob `06bba94a109d8a0031f65969212a7314ca8255fc`, identisch mit lokalem Original). Die bisherigen Architektur- und Wachstumslogs sind historische Nachweise; keine neue Ausführung wird hier behauptet. Visuelle Restkorrekturen: Folie 5, P2/P3-Terminologie und SVG-Rendering.

## 12. Dezember 2026 – exakter Branch-Stand
18/18 SQL-/Python-Dateien stimmen mit den Git-Blob-Hashes überein. Neubau erfolgreich; 51 Regressionstests OK; GV1–GV5, A1/A2 und drei Architektur-/Wachstumsskripte erfolgreich. SQLite integrity_check ok, foreign_key_check leer. SHA-256: `49a7da56b38885145e0afedeb67ac527e47db3c74c9ebccead4d7e0097b180a9`. Neue Logs: `database/test_results/regression_final.txt`, `build_final.txt`, `database_validation.txt`, `architecture_validation.txt`, `partner_interface_validation.txt`, `growth_planning_validation.txt`. Remote-Upload noch zu verifizieren.

## GitHub-Verifikation vor dem Merge – 12. Dezember 2026
Der GitHub-Tree des Branches enthielt alle 15 im Release-Manifest gelisteten Artefakte; die Dateigrössen stimmten für alle 15 Einträge mit dem Manifest überein. Der gespeicherte Regressionstest-Log meldet 51 Tests mit OK, und die Datenbankvalidierungslogs melden Integritäts- und Fremdschlüsselprüfungen mit OK. Diese Aussagen beruhen auf den hochgeladenen Logs; es wurde in diesem Verifikationsschritt kein erneuter Remote-Testlauf ausgeführt. Die im Manifest aufgeführten SHA-256-Werte wurden nicht unabhängig aus heruntergeladenen Remote-Dateibytes nachgerechnet. Die damaligen Hinweise auf noch ausstehende Uploads sind historische Vermerke und keine aktuellen Release-Blocker mehr.
