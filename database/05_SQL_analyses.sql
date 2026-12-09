-- Aufgabe 5 | Growth planning | Fictional demo data; shared regional master data.
-- A1: monthly recorded sales and current outstanding commitments.
-- Sales flows and current reservations are deliberately separate rows.
-- Current snapshot is the state of the database, not a historical month-end.
-- Sold quantities are subtracted once per reservation position.
-- Run only after reconciliation and date checks in test_sql_analyses.py.
-- Customer region is the current master-data assignment, not a historical snapshot.
WITH sold_per_reservation AS (
    SELECT res_position_id, SUM(menge) AS verkauft
    FROM verkaufsposition
    WHERE res_position_id IS NOT NULL
    GROUP BY res_position_id
),
monthly_sales AS (
    SELECT strftime('%Y-%m', v.datum) AS zeitraum,
           kr.name AS kundenregion, m.materialart, m.einheit,
           SUM(vp.menge) AS absatz,
           COUNT(DISTINCT v.verkauf_id) AS verkaeufe
    FROM verkauf v
    JOIN kunde k ON k.kunde_id = v.kunde_id
    JOIN region kr ON kr.region_id = k.region_id
    JOIN verkaufsposition vp ON vp.verkauf_id = v.verkauf_id
    JOIN materialposition m ON m.material_id = vp.material_id
    GROUP BY 1, 2, 3, 4
),
open_commitments AS (
    SELECT kr.name AS kundenregion, m.materialart, m.einheit,
           SUM(MAX(rp.menge - COALESCE(s.verkauft, 0), 0)) AS offen
    FROM reservierung r
    JOIN kunde k ON k.kunde_id = r.kunde_id
    JOIN region kr ON kr.region_id = k.region_id
    JOIN reservierungsposition rp ON rp.reservierung_id = r.reservierung_id
    JOIN materialposition m ON m.material_id = rp.material_id
    LEFT JOIN sold_per_reservation s ON s.res_position_id = rp.res_position_id
    WHERE r.status = 'AKTIV'
    GROUP BY 1, 2, 3
    HAVING SUM(MAX(rp.menge - COALESCE(s.verkauft, 0), 0)) > 0
)
SELECT zeitraum, kundenregion, materialart, einheit,
       absatz, verkaeufe, NULL AS offen_reserviert
FROM monthly_sales
UNION ALL
SELECT 'AKTUELL', kundenregion, materialart, einheit,
       NULL, NULL, offen
FROM open_commitments
ORDER BY zeitraum, kundenregion, materialart, einheit;

-- A2: monthly material flows and cumulative month-end physical stock.
-- Transfers are separate from external receipts, sales and disposal.
-- Every observed warehouse/material/unit combination is carried forward
-- through the latest recorded warehouse movement month, even with no activity.
-- Last recorded month may be incomplete; month-end means recorded balance only.
-- Movement count is distinct per warehouse/material/month; not additive across
-- warehouses when one transfer touches two warehouses.
WITH RECURSIVE legs AS (
    SELECT b.bewegung_id, b.material_id, b.nach_platz_id AS platz_id,
           date(b.datum, 'start of month') AS monat,
           b.menge AS netto,
           CASE WHEN b.bewegungstyp='EINLAGERUNG' THEN b.menge ELSE 0 END AS eingang,
           0 AS verkauf, 0 AS entsorgung,
           CASE WHEN b.bewegungstyp='UMLAGERUNG' THEN b.menge ELSE 0 END AS transfer_in,
           0 AS transfer_out
    FROM lagerbewegung b WHERE b.nach_platz_id IS NOT NULL
    UNION ALL
    SELECT b.bewegung_id, b.material_id, b.von_platz_id,
           date(b.datum, 'start of month'), -b.menge, 0,
           CASE WHEN b.bewegungstyp='AUSLAGERUNG' AND b.verk_position_id IS NOT NULL THEN b.menge ELSE 0 END,
           CASE WHEN b.bewegungstyp='AUSLAGERUNG' AND b.verwertung_id IS NOT NULL THEN b.menge ELSE 0 END,
           0, CASE WHEN b.bewegungstyp='UMLAGERUNG' THEN b.menge ELSE 0 END
    FROM lagerbewegung b WHERE b.von_platz_id IS NOT NULL
),
monthly AS (
    SELECT l.lager_id, r.name AS lagerregion, l.name AS lager,
           m.materialart, m.einheit, x.monat,
           SUM(x.eingang) AS eingang, SUM(x.verkauf) AS verkauf,
           SUM(x.entsorgung) AS entsorgung, SUM(x.transfer_in) AS transfer_in,
           SUM(x.transfer_out) AS transfer_out, SUM(x.netto) AS netto,
           COUNT(DISTINCT x.bewegung_id) AS bewegungen
    FROM legs x
    JOIN lagerplatz p ON p.lagerplatz_id=x.platz_id
    JOIN lager l ON l.lager_id=p.lager_id
    JOIN region r ON r.region_id=l.region_id
    JOIN materialposition m ON m.material_id=x.material_id
    GROUP BY l.lager_id, r.name, l.name, m.materialart, m.einheit, x.monat
),
calendar(lager_id, lagerregion, lager, materialart, einheit, monat) AS (
    SELECT lager_id, lagerregion, lager, materialart, einheit, MIN(monat)
    FROM monthly GROUP BY lager_id, lagerregion, lager, materialart, einheit
    UNION ALL
    SELECT lager_id, lagerregion, lager, materialart, einheit, date(monat,'+1 month')
    FROM calendar WHERE monat < (SELECT MAX(monat) FROM monthly)
),
filled AS (
    SELECT c.*, COALESCE(m.eingang,0) AS eingang,
           COALESCE(m.verkauf,0) AS verkauf, COALESCE(m.entsorgung,0) AS entsorgung,
           COALESCE(m.transfer_in,0) AS transfer_in, COALESCE(m.transfer_out,0) AS transfer_out,
           COALESCE(m.netto,0) AS netto, COALESCE(m.bewegungen,0) AS bewegungen
    FROM calendar c LEFT JOIN monthly m
    ON m.lager_id=c.lager_id AND m.materialart=c.materialart
    AND m.einheit=c.einheit AND m.monat=c.monat
)
SELECT strftime('%Y-%m',monat) AS monat, lagerregion, lager, materialart, einheit,
       eingang AS wareneingang, verkauf AS verkaufsauslagerung, entsorgung,
       transfer_in AS umlagerung_ein, transfer_out AS umlagerung_aus,
       netto AS nettoveraenderung,
       SUM(netto) OVER (PARTITION BY lager_id,materialart,einheit ORDER BY monat
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS monatsendbestand,
       bewegungen AS anzahl_lagerbewegungen
FROM filled
ORDER BY monat, lagerregion, lager, materialart, einheit;
