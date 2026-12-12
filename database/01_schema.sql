-- Zweitbau | Task 4 | SQLite schema aligned to the 14-entity ER model.
-- This is a case-study design, not a production ERP implementation.
PRAGMA foreign_keys = ON;

CREATE TABLE gebaeude (
  gebaeude_id INTEGER PRIMARY KEY,
  adresse TEXT NOT NULL,
  baujahr INTEGER CHECK(baujahr BETWEEN 1800 AND 2100)
);
CREATE TABLE rueckbauprojekt (
  projekt_id INTEGER PRIMARY KEY,
  gebaeude_id INTEGER NOT NULL REFERENCES gebaeude(gebaeude_id),
  startdatum TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('GEPLANT','FREIGEGEBEN','AKTIV','ABGESCHLOSSEN'))
);
CREATE TABLE materialposition (
  material_id INTEGER PRIMARY KEY,
  projekt_id INTEGER NOT NULL REFERENCES rueckbauprojekt(projekt_id),
  erfassungsart TEXT NOT NULL CHECK(erfassungsart IN ('EINZELBAUTEIL','CHARGE')),
  materialart TEXT NOT NULL,
  masse TEXT,
  zustand TEXT,
  baujahr INTEGER,
  anfangsmenge REAL NOT NULL CHECK(anfangsmenge > 0),
  einheit TEXT NOT NULL,
  ausbaudatum TEXT,
  erwartet_verfuegbar_ab TEXT,
  CHECK (erfassungsart <> 'EINZELBAUTEIL' OR (anfangsmenge = 1 AND einheit = 'Stueck'))
);
CREATE TABLE pruefung (
  pruefung_id INTEGER PRIMARY KEY,
  material_id INTEGER NOT NULL REFERENCES materialposition(material_id),
  pruefdatum TEXT NOT NULL,
  ergebnis TEXT NOT NULL CHECK(ergebnis IN ('GEEIGNET','UNGEEIGNET','OFFEN')),
  schadstoffstatus TEXT NOT NULL CHECK(schadstoffstatus IN ('UNBEDENKLICH','BELASTET','UNGEKLAERT')),
  pruefer TEXT NOT NULL
);
CREATE TABLE region (
  region_id INTEGER PRIMARY KEY,
  name TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK(length(trim(name))>0 AND name=trim(name))
);
CREATE TABLE lager (
  lager_id INTEGER PRIMARY KEY,
  region_id INTEGER NOT NULL REFERENCES region(region_id),
  name TEXT NOT NULL
);
CREATE TABLE lagerplatz (
  lagerplatz_id INTEGER PRIMARY KEY,
  lager_id INTEGER NOT NULL REFERENCES lager(lager_id),
  platzcode TEXT NOT NULL,
  UNIQUE(lager_id, platzcode)
);
CREATE TABLE kunde (
  kunde_id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  kundentyp TEXT NOT NULL CHECK(kundentyp IN ('BAUHERRSCHAFT','HANDWERK','PRIVAT')),
  region_id INTEGER NOT NULL REFERENCES region(region_id)
);
CREATE TABLE reservierung (
  reservierung_id INTEGER PRIMARY KEY,
  kunde_id INTEGER NOT NULL REFERENCES kunde(kunde_id),
  datum TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('AKTIV','STORNIERT','ERLEDIGT')) DEFAULT 'AKTIV'
);
CREATE TABLE reservierungsposition (
  res_position_id INTEGER PRIMARY KEY,
  reservierung_id INTEGER NOT NULL REFERENCES reservierung(reservierung_id),
  material_id INTEGER NOT NULL REFERENCES materialposition(material_id),
  menge REAL NOT NULL CHECK(menge > 0),
  wunschlieferdatum TEXT CHECK(wunschlieferdatum IS NULL OR (date(wunschlieferdatum,'+0 days') IS NOT NULL AND date(wunschlieferdatum,'+0 days')=wunschlieferdatum)),
  UNIQUE(reservierung_id, material_id)
);
CREATE TABLE verkauf (
  verkauf_id INTEGER PRIMARY KEY,
  kunde_id INTEGER NOT NULL REFERENCES kunde(kunde_id),
  datum TEXT NOT NULL
);
CREATE TABLE verkaufsposition (
  verk_position_id INTEGER PRIMARY KEY,
  verkauf_id INTEGER NOT NULL REFERENCES verkauf(verkauf_id),
  material_id INTEGER NOT NULL REFERENCES materialposition(material_id),
  res_position_id INTEGER REFERENCES reservierungsposition(res_position_id),
  menge REAL NOT NULL CHECK(menge > 0)
);
CREATE TABLE verwertung (
  verwertung_id INTEGER PRIMARY KEY,
  material_id INTEGER NOT NULL REFERENCES materialposition(material_id),
  verk_position_id INTEGER REFERENCES verkaufsposition(verk_position_id),
  datum TEXT NOT NULL,
  art TEXT NOT NULL CHECK(art IN ('WIEDERVERWENDUNG','ENTSORGUNG')),
  menge REAL NOT NULL CHECK(menge > 0),
  ziel TEXT NOT NULL,
  nachweis TEXT,
  -- A recorded disposal is a confirmed event, not a pending disposal plan.
  CONSTRAINT entsorgung_mit_nachweis
    CHECK (art <> 'ENTSORGUNG' OR COALESCE(length(trim(nachweis, char(9,10,11,12,13,32))),0) > 0),
  CONSTRAINT verwertung_entsorgung_ohne_verkauf
    CHECK (art <> 'ENTSORGUNG' OR verk_position_id IS NULL),
  CONSTRAINT wiederverwendung_mit_verkauf_und_nachweis
    CHECK (art <> 'WIEDERVERWENDUNG' OR (
        verk_position_id IS NOT NULL
        AND COALESCE(length(trim(nachweis, char(9,10,13,32))),0) > 0
    ))
);
CREATE TABLE lagerbewegung (
  bewegung_id INTEGER PRIMARY KEY,
  material_id INTEGER NOT NULL REFERENCES materialposition(material_id),
  von_platz_id INTEGER REFERENCES lagerplatz(lagerplatz_id),
  nach_platz_id INTEGER REFERENCES lagerplatz(lagerplatz_id),
  datum TEXT NOT NULL,
  menge REAL NOT NULL CHECK(menge > 0),
  bewegungstyp TEXT NOT NULL CHECK(bewegungstyp IN ('EINLAGERUNG','UMLAGERUNG','AUSLAGERUNG')),
  verk_position_id INTEGER REFERENCES verkaufsposition(verk_position_id),
  verwertung_id INTEGER REFERENCES verwertung(verwertung_id),
  CHECK (von_platz_id IS NOT NULL OR nach_platz_id IS NOT NULL),
  CHECK (von_platz_id IS NULL OR nach_platz_id IS NULL OR von_platz_id <> nach_platz_id),
  CHECK (
    (bewegungstyp = 'EINLAGERUNG' AND von_platz_id IS NULL AND nach_platz_id IS NOT NULL AND verk_position_id IS NULL AND verwertung_id IS NULL) OR
    (bewegungstyp = 'UMLAGERUNG' AND von_platz_id IS NOT NULL AND nach_platz_id IS NOT NULL AND verk_position_id IS NULL AND verwertung_id IS NULL) OR
    (bewegungstyp = 'AUSLAGERUNG' AND von_platz_id IS NOT NULL AND nach_platz_id IS NULL AND (verk_position_id IS NOT NULL) <> (verwertung_id IS NOT NULL))
  )
);
CREATE UNIQUE INDEX uq_auslagerung_verkauf ON lagerbewegung(verk_position_id) WHERE verk_position_id IS NOT NULL;
CREATE UNIQUE INDEX uq_auslagerung_entsorgung ON lagerbewegung(verwertung_id) WHERE verwertung_id IS NOT NULL;
CREATE INDEX idx_bewegung_material ON lagerbewegung(material_id);
CREATE INDEX idx_res_material ON reservierungsposition(material_id);
CREATE INDEX idx_sale_material ON verkaufsposition(material_id);

-- Only the most recent recorded inspection determines current clearance.
-- The inspection ID breaks ties when two results share the same date.
CREATE VIEW v_materialfreigabe AS
SELECT m.material_id, COALESCE((
    SELECT p.ergebnis='GEEIGNET' AND p.schadstoffstatus='UNBEDENKLICH'
    FROM pruefung p WHERE p.material_id=m.material_id
    ORDER BY p.pruefdatum DESC, p.pruefung_id DESC
    LIMIT 1
),0) AS freigegeben
FROM materialposition m;

-- Physical stock comes only from recorded warehouse movements.
CREATE VIEW v_lagerbestand AS
SELECT m.material_id, m.materialart, m.erfassungsart, m.einheit, m.anfangsmenge,
       COALESCE(SUM(CASE WHEN b.nach_platz_id IS NOT NULL THEN b.menge ELSE 0 END),0)
       - COALESCE(SUM(CASE WHEN b.von_platz_id IS NOT NULL THEN b.menge ELSE 0 END),0) AS physischer_bestand
FROM materialposition m LEFT JOIN lagerbewegung b ON b.material_id = m.material_id
GROUP BY m.material_id;

-- Before first receipt, cleared catalogue quantities can be reserved for planning.
-- After first receipt, only physical stock backs additional promises. Keep existing
-- reservations open and expose any uncovered quantity separately.
CREATE VIEW v_verfuegbarkeit AS
WITH mengen AS (
  SELECT x.*, f.freigegeben,
    EXISTS (SELECT 1 FROM lagerbewegung b
            WHERE b.material_id=x.material_id AND b.bewegungstyp='EINLAGERUNG') AS wareneingang_erfolgt,
    COALESCE((
      SELECT SUM(rp.menge - COALESCE((
        SELECT SUM(vp.menge) FROM verkaufsposition vp WHERE vp.res_position_id=rp.res_position_id
      ),0))
      FROM reservierungsposition rp JOIN reservierung r ON r.reservierung_id=rp.reservierung_id
      WHERE rp.material_id=x.material_id AND r.status='AKTIV'
    ),0) AS offen_reserviert
  FROM v_lagerbestand x JOIN v_materialfreigabe f USING (material_id)
), planung AS (
  SELECT mengen.*,
    CASE WHEN freigegeben=0 THEN 0
         WHEN wareneingang_erfolgt=0 THEN MAX(anfangsmenge - COALESCE((
           SELECT SUM(v.menge) FROM verwertung v
           WHERE v.material_id=mengen.material_id AND v.art='ENTSORGUNG'
           AND NOT EXISTS (SELECT 1 FROM lagerbewegung b WHERE b.verwertung_id=v.verwertung_id)
         ),0),0) ELSE physischer_bestand END AS planbare_menge
  FROM mengen
)
SELECT planung.*,
  MAX(planbare_menge - offen_reserviert,0) AS frei_verfuegbar,
  MAX(physischer_bestand - offen_reserviert,0) AS physisch_frei,
  MAX(offen_reserviert - CASE WHEN wareneingang_erfolgt=1 THEN physischer_bestand ELSE planbare_menge END,0) AS ungedeckte_reservierungsmenge
FROM planung;

-- Require documented reuse suitability before a reservation (including pre-arrival).
CREATE TRIGGER trg_reservierungsmenge BEFORE INSERT ON reservierungsposition
BEGIN
  SELECT CASE WHEN (SELECT freigegeben FROM v_materialfreigabe WHERE material_id=NEW.material_id)=0
    THEN RAISE(ABORT,'Material ist nicht fuer Reservierung freigegeben') END;
  SELECT CASE WHEN NEW.menge > (SELECT frei_verfuegbar FROM v_verfuegbarkeit WHERE material_id=NEW.material_id) + 0.000001
    THEN RAISE(ABORT,'Reservierungsmenge uebersteigt verfuegbaren Bestand') END;
  SELECT CASE WHEN (SELECT status FROM reservierung WHERE reservierung_id=NEW.reservierung_id) <> 'AKTIV'
    THEN RAISE(ABORT,'Reservierung ist nicht aktiv') END;
END;

-- Validate reservation/sale customer, material, remaining reserved quantity,
-- and protect free stock when selling without a reservation.
CREATE TRIGGER trg_verkauf_menge BEFORE INSERT ON verkaufsposition
BEGIN
 SELECT CASE WHEN (SELECT freigegeben FROM v_materialfreigabe WHERE material_id=NEW.material_id)=0
    THEN RAISE(ABORT,'Material ist nicht fuer Verkauf freigegeben') END;
 SELECT CASE WHEN NEW.menge > (
    SELECT physischer_bestand FROM v_lagerbestand WHERE material_id=NEW.material_id
 ) + 0.000001 THEN RAISE(ABORT,'Verkaufsmenge uebersteigt physischen Bestand') END;
 SELECT CASE WHEN NEW.res_position_id IS NOT NULL AND (
    (SELECT rp.material_id FROM reservierungsposition rp WHERE rp.res_position_id=NEW.res_position_id) <> NEW.material_id OR
    (SELECT r.kunde_id FROM reservierungsposition rp JOIN reservierung r ON r.reservierung_id=rp.reservierung_id WHERE rp.res_position_id=NEW.res_position_id) <>
    (SELECT kunde_id FROM verkauf WHERE verkauf_id=NEW.verkauf_id) OR
    (SELECT r.status FROM reservierungsposition rp JOIN reservierung r ON r.reservierung_id=rp.reservierung_id WHERE rp.res_position_id=NEW.res_position_id) <> 'AKTIV'
 ) THEN RAISE(ABORT,'Verkauf passt nicht zur aktiven Reservierung') END;
 SELECT CASE WHEN NEW.res_position_id IS NOT NULL AND NEW.menge > (
    SELECT rp.menge - COALESCE((SELECT SUM(vp.menge) FROM verkaufsposition vp WHERE vp.res_position_id=rp.res_position_id),0)
    FROM reservierungsposition rp WHERE rp.res_position_id=NEW.res_position_id
 ) + 0.000001 THEN RAISE(ABORT,'Verkauf uebersteigt offene Reservierung') END;
 SELECT CASE WHEN NEW.res_position_id IS NULL AND NEW.menge > (
    SELECT physisch_frei FROM v_verfuegbarkeit WHERE material_id=NEW.material_id
 ) + 0.000001 THEN RAISE(ABORT,'Unreservierter Verkauf uebersteigt freien Bestand') END;
END;

-- An outbound movement must correspond to exactly one sales position or disposal record.
CREATE TRIGGER trg_auslagerung BEFORE INSERT ON lagerbewegung
WHEN NEW.bewegungstyp='AUSLAGERUNG'
BEGIN
 SELECT CASE WHEN NEW.verk_position_id IS NOT NULL AND
   (SELECT freigegeben FROM v_materialfreigabe WHERE material_id=NEW.material_id)=0
 THEN RAISE(ABORT,'Material ist nicht fuer Auslagerung zum Verkauf freigegeben') END;
 -- Disposal must protect existing commitments even when the material lacks reuse clearance.
 SELECT CASE WHEN NEW.verwertung_id IS NOT NULL AND NEW.menge >
   (SELECT physisch_frei FROM v_verfuegbarkeit WHERE material_id=NEW.material_id) + 0.000001
 THEN RAISE(ABORT,'Entsorgung wuerde reservierten Bestand verbrauchen') END;
 SELECT CASE WHEN NEW.menge > COALESCE((
   SELECT SUM(CASE WHEN b.nach_platz_id=NEW.von_platz_id THEN b.menge ELSE -b.menge END)
   FROM lagerbewegung b WHERE b.material_id=NEW.material_id AND
      (b.nach_platz_id=NEW.von_platz_id OR b.von_platz_id=NEW.von_platz_id)
 ),0) + 0.000001 THEN RAISE(ABORT,'Nicht genug physischer Bestand am Lagerplatz') END;
 SELECT CASE WHEN NEW.verk_position_id IS NOT NULL AND NOT EXISTS (
   SELECT 1 FROM verkaufsposition vp WHERE vp.verk_position_id=NEW.verk_position_id
   AND vp.material_id=NEW.material_id AND vp.menge=NEW.menge
 ) THEN RAISE(ABORT,'Auslagerung passt nicht zur Verkaufsposition') END;
 SELECT CASE WHEN NEW.verwertung_id IS NOT NULL AND NOT EXISTS (
   SELECT 1 FROM verwertung v WHERE v.verwertung_id=NEW.verwertung_id AND v.material_id=NEW.material_id
   AND v.menge=NEW.menge AND v.art='ENTSORGUNG'
 ) THEN RAISE(ABORT,'Auslagerung passt nicht zur Entsorgung') END;
END;

CREATE TRIGGER trg_umlagerung BEFORE INSERT ON lagerbewegung
WHEN NEW.bewegungstyp='UMLAGERUNG'
BEGIN
 SELECT CASE WHEN NEW.menge > COALESCE((
   SELECT SUM(CASE WHEN b.nach_platz_id=NEW.von_platz_id THEN b.menge ELSE -b.menge END)
   FROM lagerbewegung b WHERE b.material_id=NEW.material_id AND
      (b.nach_platz_id=NEW.von_platz_id OR b.von_platz_id=NEW.von_platz_id)
 ),0) + 0.000001 THEN RAISE(ABORT,'Nicht genug Bestand fuer Umlagerung') END;
END;

-- Incoming stock from outside must not exceed the original catalogued quantity.
CREATE TRIGGER trg_einlagerung BEFORE INSERT ON lagerbewegung
WHEN NEW.bewegungstyp='EINLAGERUNG'
BEGIN
 SELECT CASE WHEN NEW.menge + COALESCE((SELECT SUM(menge) FROM lagerbewegung
   WHERE material_id=NEW.material_id AND bewegungstyp='EINLAGERUNG'),0) >
   (SELECT anfangsmenge FROM materialposition WHERE material_id=NEW.material_id)
   - COALESCE((SELECT SUM(v.menge) FROM verwertung v
      WHERE v.material_id=NEW.material_id AND v.art='ENTSORGUNG'
      AND NOT EXISTS (SELECT 1 FROM lagerbewegung b WHERE b.verwertung_id=v.verwertung_id)),0)
   + 0.000001
 THEN RAISE(ABORT,'Einlagerung uebersteigt katalogisierte Anfangsmenge') END;
END;

-- A tracked component is always booked as one item at every step. Lots can
-- still use fractional quantities in units such as area or mass.
CREATE TRIGGER trg_reservierungsposition_einzelbauteil_insert BEFORE INSERT ON reservierungsposition
WHEN NEW.menge <> 1 AND (SELECT erfassungsart FROM materialposition WHERE material_id=NEW.material_id)='EINZELBAUTEIL'
BEGIN
 SELECT RAISE(ABORT,'Einzelbauteil muss mit genau einem Stueck gebucht werden');
END;

CREATE TRIGGER trg_reservierungsposition_einzelbauteil_update BEFORE UPDATE OF material_id, menge ON reservierungsposition
WHEN NEW.menge <> 1 AND (SELECT erfassungsart FROM materialposition WHERE material_id=NEW.material_id)='EINZELBAUTEIL'
BEGIN
 SELECT RAISE(ABORT,'Einzelbauteil muss mit genau einem Stueck gebucht werden');
END;

CREATE TRIGGER trg_verkaufsposition_einzelbauteil_insert BEFORE INSERT ON verkaufsposition
WHEN NEW.menge <> 1 AND (SELECT erfassungsart FROM materialposition WHERE material_id=NEW.material_id)='EINZELBAUTEIL'
BEGIN
 SELECT RAISE(ABORT,'Einzelbauteil muss mit genau einem Stueck gebucht werden');
END;

CREATE TRIGGER trg_verkaufsposition_einzelbauteil_update BEFORE UPDATE OF material_id, menge ON verkaufsposition
WHEN NEW.menge <> 1 AND (SELECT erfassungsart FROM materialposition WHERE material_id=NEW.material_id)='EINZELBAUTEIL'
BEGIN
 SELECT RAISE(ABORT,'Einzelbauteil muss mit genau einem Stueck gebucht werden');
END;

CREATE TRIGGER trg_lagerbewegung_einzelbauteil_insert BEFORE INSERT ON lagerbewegung
WHEN NEW.menge <> 1 AND (SELECT erfassungsart FROM materialposition WHERE material_id=NEW.material_id)='EINZELBAUTEIL'
BEGIN
 SELECT RAISE(ABORT,'Einzelbauteil muss mit genau einem Stueck gebucht werden');
END;

CREATE TRIGGER trg_lagerbewegung_einzelbauteil_update BEFORE UPDATE OF material_id, menge ON lagerbewegung
WHEN NEW.menge <> 1 AND (SELECT erfassungsart FROM materialposition WHERE material_id=NEW.material_id)='EINZELBAUTEIL'
BEGIN
 SELECT RAISE(ABORT,'Einzelbauteil muss mit genau einem Stueck gebucht werden');
END;

CREATE TRIGGER trg_verwertung_einzelbauteil_insert BEFORE INSERT ON verwertung
WHEN NEW.menge <> 1 AND (SELECT erfassungsart FROM materialposition WHERE material_id=NEW.material_id)='EINZELBAUTEIL'
BEGIN
 SELECT RAISE(ABORT,'Einzelbauteil muss mit genau einem Stueck gebucht werden');
END;

CREATE TRIGGER trg_verwertung_einzelbauteil_update BEFORE UPDATE OF material_id, menge ON verwertung
WHEN NEW.menge <> 1 AND (SELECT erfassungsart FROM materialposition WHERE material_id=NEW.material_id)='EINZELBAUTEIL'
BEGIN
 SELECT RAISE(ABORT,'Einzelbauteil muss mit genau einem Stueck gebucht werden');
END;

-- Piece-count semantics: fractional quantities remain valid for mass/area/volume.
CREATE TRIGGER trg_reservierungsposition_stueck_insert BEFORE INSERT ON reservierungsposition
WHEN NEW.menge <> CAST(NEW.menge AS INTEGER) AND (SELECT einheit FROM materialposition WHERE material_id=NEW.material_id)='Stueck'
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;

CREATE TRIGGER trg_reservierungsposition_stueck_update BEFORE UPDATE OF material_id, menge ON reservierungsposition
WHEN NEW.menge <> CAST(NEW.menge AS INTEGER) AND (SELECT einheit FROM materialposition WHERE material_id=NEW.material_id)='Stueck'
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;

CREATE TRIGGER trg_verkaufsposition_stueck_insert BEFORE INSERT ON verkaufsposition
WHEN NEW.menge <> CAST(NEW.menge AS INTEGER) AND (SELECT einheit FROM materialposition WHERE material_id=NEW.material_id)='Stueck'
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;

CREATE TRIGGER trg_verkaufsposition_stueck_update BEFORE UPDATE OF material_id, menge ON verkaufsposition
WHEN NEW.menge <> CAST(NEW.menge AS INTEGER) AND (SELECT einheit FROM materialposition WHERE material_id=NEW.material_id)='Stueck'
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;

CREATE TRIGGER trg_lagerbewegung_stueck_insert BEFORE INSERT ON lagerbewegung
WHEN NEW.menge <> CAST(NEW.menge AS INTEGER) AND (SELECT einheit FROM materialposition WHERE material_id=NEW.material_id)='Stueck'
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;

CREATE TRIGGER trg_lagerbewegung_stueck_update BEFORE UPDATE OF material_id, menge ON lagerbewegung
WHEN NEW.menge <> CAST(NEW.menge AS INTEGER) AND (SELECT einheit FROM materialposition WHERE material_id=NEW.material_id)='Stueck'
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;

CREATE TRIGGER trg_verwertung_stueck_insert BEFORE INSERT ON verwertung
WHEN NEW.menge <> CAST(NEW.menge AS INTEGER) AND (SELECT einheit FROM materialposition WHERE material_id=NEW.material_id)='Stueck'
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;

CREATE TRIGGER trg_verwertung_stueck_update BEFORE UPDATE OF material_id, menge ON verwertung
WHEN NEW.menge <> CAST(NEW.menge AS INTEGER) AND (SELECT einheit FROM materialposition WHERE material_id=NEW.material_id)='Stueck'
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;

CREATE TRIGGER trg_material_stueck_insert BEFORE INSERT ON materialposition
WHEN NEW.einheit='Stueck' AND NEW.anfangsmenge <> CAST(NEW.anfangsmenge AS INTEGER)
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;
CREATE TRIGGER trg_material_stueck_update BEFORE UPDATE OF einheit, anfangsmenge ON materialposition
WHEN NEW.einheit='Stueck' AND NEW.anfangsmenge <> CAST(NEW.anfangsmenge AS INTEGER)
BEGIN
 SELECT RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein');
END;

-- A confirmed installation can refer only to a handed-over sale of the same
-- material. Multiple confirmations may split up that quantity.
CREATE TRIGGER trg_wiederverwendung_insert AFTER INSERT ON verwertung
WHEN NEW.art='WIEDERVERWENDUNG'
BEGIN
 SELECT CASE WHEN NOT EXISTS (
    SELECT 1 FROM verkaufsposition vp
    JOIN lagerbewegung b ON b.verk_position_id=vp.verk_position_id
    WHERE vp.verk_position_id=NEW.verk_position_id AND vp.material_id=NEW.material_id
 ) THEN RAISE(ABORT,'Wiederverwendung erfordert eine passende uebergebene Verkaufsposition') END;
 SELECT CASE WHEN (
    SELECT SUM(v.menge) FROM verwertung v
    WHERE v.verk_position_id=NEW.verk_position_id AND v.art='WIEDERVERWENDUNG'
 ) > (
    SELECT b.menge FROM lagerbewegung b WHERE b.verk_position_id=NEW.verk_position_id
 ) + 0.000001 THEN RAISE(ABORT,'Wiederverwendung uebersteigt uebergebene Menge') END;
END;

CREATE TRIGGER trg_wiederverwendung_update AFTER UPDATE OF art, material_id, verk_position_id, menge ON verwertung
WHEN NEW.art='WIEDERVERWENDUNG'
BEGIN
 SELECT CASE WHEN NOT EXISTS (
    SELECT 1 FROM verkaufsposition vp
    JOIN lagerbewegung b ON b.verk_position_id=vp.verk_position_id
    WHERE vp.verk_position_id=NEW.verk_position_id AND vp.material_id=NEW.material_id
 ) THEN RAISE(ABORT,'Wiederverwendung erfordert eine passende uebergebene Verkaufsposition') END;
 SELECT CASE WHEN (
    SELECT SUM(v.menge) FROM verwertung v
    WHERE v.verk_position_id=NEW.verk_position_id AND v.art='WIEDERVERWENDUNG'
 ) > (
    SELECT b.menge FROM lagerbewegung b WHERE b.verk_position_id=NEW.verk_position_id
 ) + 0.000001 THEN RAISE(ABORT,'Wiederverwendung uebersteigt uebergebene Menge') END;
END;

-- Before first receipt, disposal reduces the catalogue quantity, not warehouse stock.
-- After receipt, disposal and its outbound movement must be booked atomically.
CREATE TRIGGER trg_entsorgung_vor_einlagerung BEFORE INSERT ON verwertung
WHEN NEW.art='ENTSORGUNG' AND NOT EXISTS (SELECT 1 FROM lagerbewegung WHERE material_id=NEW.material_id AND bewegungstyp='EINLAGERUNG')
BEGIN
 SELECT CASE WHEN NEW.menge + COALESCE((SELECT SUM(menge) FROM verwertung WHERE material_id=NEW.material_id AND art='ENTSORGUNG'),0) > (SELECT anfangsmenge FROM materialposition WHERE material_id=NEW.material_id) + 0.000001
 THEN RAISE(ABORT,'Entsorgung uebersteigt katalogisierte Anfangsmenge') END;
END;

CREATE TRIGGER trg_wunschlieferdatum_insert BEFORE INSERT ON reservierungsposition
WHEN NEW.wunschlieferdatum IS NOT NULL
BEGIN
 SELECT CASE WHEN NEW.wunschlieferdatum < (SELECT datum FROM reservierung WHERE reservierung_id=NEW.reservierung_id) THEN RAISE(ABORT,'Wunschlieferdatum liegt vor Reservierung') END;
 SELECT CASE WHEN NOT EXISTS (SELECT 1 FROM lagerbewegung WHERE material_id=NEW.material_id AND bewegungstyp='EINLAGERUNG') AND NOT EXISTS (SELECT 1 FROM materialposition WHERE material_id=NEW.material_id AND erwartet_verfuegbar_ab IS NOT NULL AND date(erwartet_verfuegbar_ab,'+0 days')=erwartet_verfuegbar_ab AND erwartet_verfuegbar_ab <= NEW.wunschlieferdatum) THEN RAISE(ABORT,'Wunschlieferdatum nicht durch erwartete Verfuegbarkeit gedeckt') END;
END;

CREATE TRIGGER trg_wunschlieferdatum_update BEFORE UPDATE OF material_id, reservierung_id, wunschlieferdatum ON reservierungsposition
WHEN NEW.wunschlieferdatum IS NOT NULL
BEGIN
 SELECT CASE WHEN NEW.wunschlieferdatum < (SELECT datum FROM reservierung WHERE reservierung_id=NEW.reservierung_id) THEN RAISE(ABORT,'Wunschlieferdatum liegt vor Reservierung') END;
 SELECT CASE WHEN NOT EXISTS (SELECT 1 FROM lagerbewegung WHERE material_id=NEW.material_id AND bewegungstyp='EINLAGERUNG') AND NOT EXISTS (SELECT 1 FROM materialposition WHERE material_id=NEW.material_id AND erwartet_verfuegbar_ab IS NOT NULL AND date(erwartet_verfuegbar_ab,'+0 days')=erwartet_verfuegbar_ab AND erwartet_verfuegbar_ab <= NEW.wunschlieferdatum) THEN RAISE(ABORT,'Wunschlieferdatum nicht durch erwartete Verfuegbarkeit gedeckt') END;
END;

-- Booked facts are append-only in this case-study workflow. Corrections require
-- a separately designed reversal workflow (outside the current case scope).
CREATE TRIGGER trg_lagerbewegung_immutable_update BEFORE UPDATE ON lagerbewegung
BEGIN
 SELECT RAISE(ABORT,'Gebuchte Geschaeftsvorfaelle sind unveraenderlich');
END;
CREATE TRIGGER trg_lagerbewegung_immutable_delete BEFORE DELETE ON lagerbewegung
BEGIN
 SELECT RAISE(ABORT,'Gebuchte Geschaeftsvorfaelle sind unveraenderlich');
END;
CREATE TRIGGER trg_verkaufsposition_immutable_update BEFORE UPDATE ON verkaufsposition
BEGIN
 SELECT RAISE(ABORT,'Gebuchte Geschaeftsvorfaelle sind unveraenderlich');
END;
CREATE TRIGGER trg_verkaufsposition_immutable_delete BEFORE DELETE ON verkaufsposition
BEGIN
 SELECT RAISE(ABORT,'Gebuchte Geschaeftsvorfaelle sind unveraenderlich');
END;
CREATE TRIGGER trg_verwertung_immutable_update BEFORE UPDATE ON verwertung
BEGIN
 SELECT RAISE(ABORT,'Gebuchte Geschaeftsvorfaelle sind unveraenderlich');
END;
CREATE TRIGGER trg_verwertung_immutable_delete BEFORE DELETE ON verwertung
BEGIN
 SELECT RAISE(ABORT,'Gebuchte Geschaeftsvorfaelle sind unveraenderlich');
END;

-- Reconciliation at transaction boundaries: pre-receipt disposal is legitimate.
-- Date ordering assumes ISO dates and chronological booking; same-day disposal
-- without a movement is conservatively flagged for review.
CREATE VIEW v_buchungsabweichungen AS
SELECT 'VERKAUF_OHNE_ABGANG' AS art, vp.verk_position_id AS beleg_id, vp.material_id
FROM verkaufsposition vp WHERE NOT EXISTS (SELECT 1 FROM lagerbewegung b WHERE b.verk_position_id=vp.verk_position_id)
UNION ALL
SELECT 'ENTSORGUNG_OHNE_ABGANG', v.verwertung_id, v.material_id
FROM verwertung v WHERE v.art='ENTSORGUNG'
AND NOT EXISTS (SELECT 1 FROM lagerbewegung b WHERE b.verwertung_id=v.verwertung_id)
AND EXISTS (SELECT 1 FROM lagerbewegung b WHERE b.material_id=v.material_id AND b.bewegungstyp='EINLAGERUNG' AND b.datum<=v.datum);


-- Reservation amendments preserve identity and already booked sales.
CREATE TRIGGER trg_reservierungsposition_identitaet BEFORE UPDATE OF res_position_id,reservierung_id,material_id ON reservierungsposition
WHEN NEW.res_position_id<>OLD.res_position_id OR NEW.reservierung_id<>OLD.reservierung_id OR NEW.material_id<>OLD.material_id
BEGIN
 SELECT RAISE(ABORT,'Identitaet der Reservierungsposition ist unveraenderlich');
END;
CREATE TRIGGER trg_reservierungsmenge_update BEFORE UPDATE OF menge ON reservierungsposition
WHEN NEW.menge<>OLD.menge
BEGIN
 SELECT CASE WHEN (SELECT einheit FROM materialposition WHERE material_id=NEW.material_id)='Stueck' AND NEW.menge<>CAST(NEW.menge AS INTEGER)
 THEN RAISE(ABORT,'Stueckmengen muessen ganzzahlig sein') END;
 SELECT CASE WHEN (SELECT status FROM reservierung WHERE reservierung_id=OLD.reservierung_id)<>'AKTIV'
 THEN RAISE(ABORT,'Reservierung ist nicht aktiv') END;
 SELECT CASE WHEN NEW.menge < COALESCE((SELECT SUM(menge) FROM verkaufsposition WHERE res_position_id=OLD.res_position_id),0)
 THEN RAISE(ABORT,'Reservierungsmenge unterschreitet verkaufte Menge') END;
 -- Reductions remain possible even if a later inspection or receipt creates a shortage.
 SELECT CASE WHEN NEW.menge>OLD.menge AND (SELECT freigegeben FROM v_materialfreigabe WHERE material_id=OLD.material_id)=0
 THEN RAISE(ABORT,'Material ist nicht fuer Reservierung freigegeben') END;
 SELECT CASE WHEN NEW.menge>OLD.menge AND NEW.menge-OLD.menge >
 (SELECT frei_verfuegbar FROM v_verfuegbarkeit WHERE material_id=OLD.material_id)+0.000001
 THEN RAISE(ABORT,'Reservierungsmenge uebersteigt verfuegbaren Bestand') END;
END;
-- Completion requires every position to be fully sold AND handed over.
CREATE TRIGGER trg_reservierung_abschluss_insert BEFORE INSERT ON reservierung
WHEN NEW.status='ERLEDIGT'
BEGIN
 SELECT RAISE(ABORT,'Reservierung ohne erfuellte Positionen nicht abschliessbar');
END;
CREATE TRIGGER trg_reservierung_status BEFORE UPDATE OF status ON reservierung
WHEN NEW.status<>OLD.status
BEGIN
 SELECT CASE WHEN OLD.status<>'AKTIV'
 THEN RAISE(ABORT,'Abgeschlossene oder stornierte Reservierung ist endgueltig') END;
 SELECT CASE WHEN NEW.status='ERLEDIGT' AND (
 NOT EXISTS (SELECT 1 FROM reservierungsposition WHERE reservierung_id=OLD.reservierung_id)
 OR EXISTS (SELECT 1 FROM reservierungsposition rp WHERE rp.reservierung_id=OLD.reservierung_id
 AND ABS(rp.menge-COALESCE((SELECT SUM(b.menge) FROM verkaufsposition vp JOIN lagerbewegung b ON b.verk_position_id=vp.verk_position_id WHERE vp.res_position_id=rp.res_position_id),0))>0.000001))
 THEN RAISE(ABORT,'Reservierung hat nicht uebergebene Restmengen') END;
END;
CREATE TRIGGER trg_reservierung_kunde BEFORE UPDATE OF kunde_id ON reservierung
WHEN NEW.kunde_id<>OLD.kunde_id AND EXISTS (SELECT 1 FROM reservierungsposition WHERE reservierung_id=OLD.reservierung_id)
BEGIN
 SELECT RAISE(ABORT,'Kunde einer gebuchten Reservierung ist unveraenderlich');
END;
CREATE TRIGGER trg_reservierungsposition_delete BEFORE DELETE ON reservierungsposition
BEGIN
 SELECT RAISE(ABORT,'Reservierungsposition nicht loeschen; Reservierung stornieren');
END;
