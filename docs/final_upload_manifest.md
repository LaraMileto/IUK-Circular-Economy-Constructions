# Finaler GitHub-Artefaktabgleich – 9. Dezember 2026

**Zielbranch:** `improvement/final`; `main` unverändert lassen.

Dieses Manifest dokumentiert die lokal vorbereiteten **zehn Dateien** aus `Zweitbau_final_GitHub_upload.zip`. Die Hashes sind SHA-256 des *Inhalts* jeder Datei. Das Manifest bedeutet **nicht**, dass die Dateien bereits auf GitHub liegen. Der direkte Transfer der lokalen Binärdateien war über den derzeit verfügbaren GitHub-Konnektor nicht möglich.

**Synchronisierungsstand:** Alle **sechs Protokolle** und der detaillierte **SVG-ER-Export** wurden über die GitHub-Verbindung synchronisiert und über den Git-Blob-SHA-1 exakt mit den lokal vorbereiteten Dateien abgeglichen. **Nur noch drei Binärdateien aus diesem Paket stehen aus:** die PowerPoint, das ER-PNG und die SQLite-Datei. Die separat zu kontrollierende vereinfachte ER-Grafik `ER_model.png` ist nicht Bestandteil dieses Pakets. Die SHA-256-Werte aller lokal vorbereiteten Dateien sind weiterhin unten dokumentiert.

| Relativer Repository-Pfad | Bytes | SHA-256 |
|---|---:|---|
| `presentation/Zweitbau_CaseC_final_geprueft.pptx` | 3102345 | `89209323ca3624cbbfafa12680472d9cc8856bb8f833bd1347b90c90fc033bb6` |
| `diagrams/ER_diagram/ER_model_detailed.png` | 847985 | `effc61e173bf45e38960f65bd1a279d58e0c60c84a370ea4c0f164f64faca00c` |
| `diagrams/ER_diagram/ER_model_detailed.svg` | 75118 | `399607f8d2a79f76f61f5f3d4ff8b258bfaed9ddc9161c1d192a33250c1242b2` |
| `database/zweitbau.sqlite` | 122880 | `56863644200a9e18947fd3ff453259936ea42569a4d6f295dfae5895fa39910b` |
| `database/test_results/growth_planning_validation.txt` | 8887 | `770e034a4bdfd60e0f5fef582a47b036d8eacd5b7453918db951ca925372fea3` |
| `database/test_results/sql_analysis_results.txt` | 1622 | `102a2882072a5f58ab219270349572fdca5886dc8d8ae712c68f807eda53a039` |
| `database/test_results/database_validation.txt` | 589 | `7a76d204678350f8f25cf5db0af58106e7363e302d56dc4cfbd16a406f3b97c3` |
| `database/test_results/regression_tests.txt` | 731 | `7e414b25ff42b634c19b63fafb4cdc672379a8e2e6beb9aae6166cf63d35123a` |
| `database/test_results/partner_interface_validation.txt` | 845 | `380b5a597a07bfe7067f308facf9a44cc3bbf94fdd55033ada2891999f409d4b` |
| `database/test_results/architecture_validation.txt` | 2310 | `8dfdd6f3000e332f0c55608f793ff49c6407a33adfaf0ea8996f20005cb06d24` |

## Bereits über die GitHub-Verbindung aktualisiert

- `docs/ki_reflexion.md`: vom Projektverantwortlichen bestätigte Eigenleistungen, tatsächliches Fehlbeispiel und verwendete Prüfkriterien.
- `README.md`: KI-Reflexionsstatus, Reproduzierbarkeit und noch ausstehender Dateiabgleich.

## Bei der Übernahme prüfen

1. Die zehn Dateien aus der ZIP **in die bestehenden Pfade** des Branches hochladen, nicht die ZIP selbst. Vorhandene Dateien ersetzen, keine doppelte Präsentation anlegen.
2. Bei Bild- und Binärdateien die obigen SHA-256-Hashes mit den lokal übertragenen Dateien abgleichen.
3. Prüfen, dass `presentation/Zweitbau_CaseC_final_geprueft.pptx` den Stand **nach** Ergänzung der Folie 34 enthält.
4. Kontrollieren, ob die vereinfachte ER-Abbildung `diagrams/ER_diagram/ER_model.png` fachlich mit dem aktuellen REGION–KUNDE-Bezug übereinstimmt: Dieses Bild ist **nicht** im zehnteiligen Paket und muss separat geprüft beziehungsweise exportiert werden.
5. Sich vergewissern, dass `database/test_db.py`, die 43 Regressionstests, `06_architecture_validation.py`, `07_partner_interface_validation.py` und `08_growth_planning_validation.py` mit der übertragenen Datenbank funktionieren.
6. Status der KI-Deklaration-Folie 34 (versteckt) und persönliche deutsche Audioaufnahme vor der finalen Einreichung klären.
7. Erst nach vollständigem Abgleich einen Merge in `main` erwägen.

Die im Manifest aufgeführten Testresultate gelten für den lokal überprüften Stand; aus ihnen folgt **nicht**, dass ein späterer GitHub-Upload ebenfalls verifiziert wurde.
