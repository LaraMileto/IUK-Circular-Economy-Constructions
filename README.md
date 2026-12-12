# IUK_Circular_Economy_Constructions
# Zweitbau — Circular Economy in Construction

**University of St. Gallen (HSG)**  
**Course:** Informations- und Kommunikationstechnologien (IKT)  
**Semester:** Autumn 2026  
**Case C: Zweitbau**

## 1. Project Overview

Zweitbau is a fictional Swiss company specialising in the recovery, preparation, storage, and resale of reusable building components from demolition projects.

Its core value proposition is the **end-to-end traceability of construction materials**, from their original building through dismantling, inspection, warehousing, reservation, and sale to their eventual reuse or disposal.

The company initially operates one warehouse and handles approximately two dismantling projects per month. Its long-term objective is to expand into three regions within four years.

This project develops a business process, data, and IT architecture concept to support that growth.

## 2. Project Objectives

The project addresses seven tasks:

1. **Business scope and assumptions:** Define the relevant business activities and modelling assumptions.
2. **Business process modelling:** Design three Event-driven Process Chains (EPCs).
3. **Data modelling:** Develop an Entity-Relationship (ER) model.
4. **Database implementation:** Implement a relational SQLite database and five business transactions.
5. **SQL analyses:** Develop two analyses to support growth planning.
6. **Enterprise Architecture Management:** Identify scaling risks and corresponding architecture principles.
7. **Critical AI reflection:** Document and critically evaluate the use of AI throughout the project.

## 3. Business Processes

Three business processes form the basis of the information system. Each diagram shows the full flow on a single canvas. The F-numbers link each function to its roles and information objects.

| Process | Full diagram on GitHub | Editable file |
|---|---|---|
| Bauteilgewinnung und Einlagerung | [View SVG](diagrams/business_processes/01_bauteilgewinnung_einlagerung.svg) | [Open or download .drawio](diagrams/business_processes/01_bauteilgewinnung_einlagerung.drawio) |
| Reservierung, Verkauf und Verwertung | [View SVG](diagrams/business_processes/02_reservierung_verkauf_verwertung.svg) | [Open or download .drawio](diagrams/business_processes/02_reservierung_verkauf_verwertung.drawio) |
| Managementinformationsversorgung | [View SVG](diagrams/business_processes/03_managementinformationsversorgung.svg) | [Open or download .drawio](diagrams/business_processes/03_managementinformationsversorgung.drawio) |

Use the SVG links to view the diagram in GitHub. To edit, download the corresponding `.drawio` file and open it in diagrams.net.

### Process 1 — Component Recovery and Warehousing

*Bauteilgewinnung und Einlagerung*

Covers component identification, cataloguing, inspections, selective dismantling, preparation, transportation, and warehousing.

### Process 2 — Reservation, Sales and Material Destination

*Reservierung, Verkauf und Verwertung*

Covers customer inquiries, availability checks, reservations, sales, and the documentation of material reuse or disposal.

### Process 3 — Management Information Provision

*Managementinformationsversorgung*

Checks reporting periods, regions, units and data quality; prepares A1 (monthly regional sales and current open commitments) and A2 (monthly warehouse flows and cumulative stock) in parallel; consolidates both reports for management to assess locations, warehouse resources and further evidence needs. See the [updated eEPK](diagrams/business_processes/03_managementinformationsversorgung.svg).

The processes are modelled using EPC notation introduced in the course.

## 4. Data Model

- [ER overview](diagrams/ER_diagram/ER_model.png)
- [Detailed SQLite ER diagram (zoomable SVG)](diagrams/ER_diagram/ER_model_detailed.svg) · [Editable Graphviz source](diagrams/ER_diagram/ER_model_detailed.dot)

The updated detailed DOT source shows all 14 tables, 70 columns and 20 foreign keys. Each FK row gives its cardinalities in both directions: child to parent, then parent to child. The two warehouse location roles (origin and destination) are separate references. A sale line or disposal record can link to at most one outbound movement through unique indexes. For reuse, a matching handed-over sale and a nonblank evidence reference are required. See the [SQLite schema](database/01_schema.sql) for the conditional checks and triggers.

The database is based on an ER model containing **14 entities**, covering:

- Buildings and dismantling projects
- Building components and material lots
- Inspections
- Regions, warehouses, and storage locations
- Warehouse movements
- Customers and reservations
- Sales and sale positions
- Material reuse and disposal

### Hybrid Material Tracking

Zweitbau uses a hybrid tracking approach:

- **Individual components:** Windows, doors, and other individually identifiable items are registered separately.
- **Material lots:** Homogeneous materials, such as bricks, can be registered in quantities and sold or reserved partially.

Each tracked component or material lot receives a unique material identifier.

This design supports inventory management and material traceability while accommodating different material types.

## 5. SQLite Database Implementation

The conceptual ER model was transformed into a relational SQLite database.

The implementation includes:

- 14 relational tables
- Primary and foreign keys
- Integrity constraints and triggers
- Warehouse movement records
- Reservations and sales
- SQL views for inventory and availability calculations
- Five fictional business transactions

### Business rules at booking

| Process | SQLite check | Operational responsibility |
|---|---|---|
| Clearance and reservation | Latest recorded inspection date, then highest inspection ID. Reservation, sale and customer outbound movement require a suitable, uncontaminated result. | Quality assurance assesses and records the result. Sales agrees dates and follows up on affected reservations. |
| Partial receipt | A first receipt switches new commitments from cleared expected quantity to cleared physical stock. Existing reservations stay open. The availability view shows free quantity and the uncovered reserved quantity independently. | Warehouse books the accepted quantity. Sales agrees a partial delivery, a later delivery or cancellation with the customer. |
| Individually tracked item | Reservation, sale, movement and disposition quantities must equal exactly one. | Warehouse identifies the specific component by its material ID. |
| Confirmed reuse | A nonblank evidence reference and a matching handed-over sale are required. Cumulative reuse cannot exceed the dispatched quantity. | Project coordination verifies the evidence and destination. |

Additional rules in the revised schema: integer quantities for Stück (continuous units remain REAL); pre-receipt disposal reduces planned availability; optional requested delivery date per reservation position; mandatory nonblank disposal evidence; shared region foreign keys for customers and warehouses; append-only sale positions, movements and recovery records. The reconciliation view detects incomplete bookings; atomic booking remains a workflow responsibility. See [integrity rules](docs/er_integritaet.md).

The fixture tests these booking paths and the five demo transactions. It assumes the transaction scripts record sale and dispatch together. Arbitrary retrospective edits to earlier booked transactions are outside the prototype workflow.

### Database Files

| File | Description |
|---|---|
| `01_schema.sql` | Creates tables, constraints, triggers, and views |
| `02_setup.sql` | Inserts initial reference and inventory data |
| `03_five_transactions.sql` | Implements five business transactions |
| `04_proofs.sql` | Contains verification queries |
| `05_SQL_analyses.sql` | Monthly regional sales, open reservations and warehouse flow reports |
| `06_architecture_validation.py` | New warehouse functional extensibility test |
| `07_partner_interface_validation.py` | Material traceability and versioned CSV validation |
| `08_growth_planning_validation.py` | Six-month three-region scenario and independent SQL expected-value checks |
| `test_results/` | Fresh execution logs in the release package; historical logs retained |
| `build_db.py` | Builds the SQLite database |
| `test_db.py` | Runs automated validation tests |
| `zweitbau.sqlite` | Validated rebuilt SQLite binary; confirmed present on GitHub (remote checksum not independently recalculated) |

All database files are located in the `database/` directory.

## 6. Reproducing the Database

### Requirements

- Python 3 with the built-in `sqlite3` module
- A terminal or an IDE such as Visual Studio Code
- An optional SQLite viewer for inspecting the database

No additional Python packages are required for the database scripts.

### Verify the hand-in database

From the repository root, run:

```sh
python3 database/test_db.py
```

This rebuilds the five business cases in a temporary directory, checks the shipped `database/zweitbau.sqlite` against that build, and runs the integrity checks and both SQL reports. It also verifies the four booking rules on a copy. The checked-in database can be opened directly with a SQLite viewer.

The disposal demonstration uses batch 102 at B-01. GV5 books 25 bricks. After all five cases, 375 are physically in stock, 50 are reserved and 325 are free. The test on a copy books 325 successfully, then rolls it back. A new attempt to book 326 is rejected with `Entsorgung wuerde reservierten Bestand verbrauchen`. The rollback also removes the attempted disposition record and restores the starting state.

To regenerate the repository's SQLite file from the source scripts, run `python3 database/build_db.py`.

**Reproducibility warning:** this command deletes and replaces `database/zweitbau.sqlite`. Reproducibility is checked at the schema and logical-data level, not by requiring byte-identical SQLite files across rebuilds or SQLite versions. Use `python3 database/test_db.py` for non-destructive validation and inspect `git status` before committing a regenerated binary. The SHA-256 checks in the scenario scripts verify that their own runs leave the original file unchanged.

### Revised implementation validation

After rebuilding the database, run:

```sh
python3 database/build_db.py
python3 database/test_db.py
python3 -m unittest discover -s database -p 'test_*.py'
python3 database/06_architecture_validation.py
python3 database/07_partner_interface_validation.py
python3 database/08_growth_planning_validation.py
```

The [validation record](docs/runtime_validation.md) documents the exact branch-source rebuild (18/18 source files matched), 51 successful regression tests and three successful architecture/growth scripts. See [final regression log](database/test_results/regression_final.txt). All 15 release-manifest files are present remotely with matching byte sizes. The saved SHA-256 hashes have not been independently recalculated from downloaded remote bytes.

## 7. Five Business Transactions

The database demonstrates Process 2 using fictional test data.

| ID | Transaction | Quantity |
|---|---|---|
| GV1 | Reservation of an individual window | 1 unit |
| GV2 | Reservation of reclaimed bricks | 150 units |
| GV3 | Sale and handover of the window | 1 unit |
| GV4 | Partial sale of the reserved brick lot | 100 units |
| GV5 | Disposal of unsold bricks | 25 units |

### Example: Brick Inventory

Initial quantity: **500 bricks**

- Sold: 100 bricks
- Disposed of: 25 bricks
- Remaining physical stock: 375 bricks
- Still reserved: 50 bricks
- Freely available: **325 bricks**

The implementation distinguishes physical stock from active reservations, supporting quantity-based inventory management.

## 8. SQL Analyses for Growth Planning

Both implemented queries in [05_SQL_analyses.sql](database/05_SQL_analyses.sql) use the existing 14-table schema. A1 supports market development and A2 supports warehouse and resource planning.

### A1 — Regionale Absatz- und Nachfrageentwicklung

Seven tables: customer, region, sale, sale position, material position, reservation and reservation position. Customer region reflects the current master-data assignment. Monthly booked sales quantities and distinct orders are grouped by customer region, material type and unit. Current active outstanding reservations are shown separately as a snapshot, subtracting all linked partial sales once per reservation position. Cancelled reservations are excluded. Missing sales rows are not forecasts or evidence of absent market demand; zero values in presentation charts denote no recorded sales. Customer region is not necessarily the warehouse region. Unmet inquiries are not recorded.

### A2 — Regionale Lagerbestands- und Materialflussentwicklung

Five tables: warehouse movement, storage location, warehouse, region and material position. Monthly external receipts, sales dispatches, disposals and transfers are separately aggregated. Net change and cumulative physical inventory are calculated, and months without activity are carried forward for observed warehouse/material/unit combinations until the last recorded movement month. The latest month is the available data state, not necessarily a completed calendar month. Distinct movement counts measure recorded workload per warehouse/material/month; counts across warehouses are not additive for inter-warehouse transfers. Physical stock does not equal free stock; the separate availability view tracks material-level commitments. Capacity utilisation and staffing needs cannot be measured directly from the recorded quantities.

### Original fixture

| Report | Result |
|---|---|
| A1 November 2026 | Ostschweiz: 100 bricks and one window sold; current open brick reservations: 50 |
| A2 October / November 2026 | Regionallager Ost: 500 / 375 bricks; one / zero windows |
| Availability of batch 102 | 375 physical, 50 reserved, 325 free |

See [previous saved baseline SQL output](database/test_results/sql_analysis_results.txt).

### Six-month growth-planning scenario (fictional)

Run from the repository root:

```sh
python3 database/08_growth_planning_validation.py
```

The script reads the original database in read-only mode and adds fictional records to an in-memory copy. It models January–June 2027, three regions and 27 additional projects (2, 3, 4, 5, 6, 7 per month), each supplying 100 bricks. These are illustrative assumptions, not case-provided forecasts. It executes both unchanged queries and compares every output row with independently calculated expectations.

| Region | Sales Jan–Jun | Open reservations at scenario data state | June physical stock |
|---|---:|---:|---:|
| Ostschweiz | 260 | 115 | 1340 |
| Westschweiz | 385 | 45 | 480 |
| Zentralschweiz | 75 | 25 | 400 |
| Total | 720 | 185 | 2220 |

All quantities refer to bricks; open reservations include 50 from the original fixture. Opening physical stock 375 + receipts 2700 - sales 720 - physical disposals 135 = physical ending stock 2220. The 135 newly outstanding reservations are a separate quantity; including 50 from the baseline gives 185 open commitments and 2035 physically free bricks in this scenario. Transfers net to zero at company level.

A1 suggests investigating West's market potential; A2 suggests investigating East's accumulating inventory, procurement policy, storage requirements and possible redistribution. A combined management decision is to commission further evidence before investment, not to approve expansion on fictional data. The [management eEPK](diagrams/business_processes/03_managementinformationsversorgung.svg) documents this process.

The [previous saved growth-planning log](database/test_results/growth_planning_validation.txt) confirms every expected row, reconciliation, unchanged schema, integrity, foreign keys and unchanged original database SHA-256.

## 9. Enterprise Architecture Principles

Three architecture risks were identified for Zweitbau's planned expansion.

| Architecture risk | Proposed principle |
|---|---|
| Inconsistent or redundant data | Shared data model and unique identifiers |
| Complex integration with external partners | Standardised interfaces and loose coupling |
| Limited scalability | Modular and extensible system architecture |

The proposed principles follow VL05 slide 52 (Rationale, Statement, Implication, Key Action, Measure). Responsibilities and measures are proposed governance arrangements.

| Principle | Functional evidence | Proposed owner / measure |
|---|---|---|
| Shared data model and persistent IDs | Transfer 10 bricks of batch 102 from East to West; identity and provenance unchanged, duplicate ID rejected | Data management / zero ID collisions |
| Versioned standard interfaces | Fictional CSV v1: valid record accepted, unknown ID and missing status rejected; all 3 original expected decisions correct; five additional negative cases cover version, dates and status values | IT and quality assurance / share of partner records imported without correction |
| Modular, configurable architecture | West warehouse integrated without schema or SQL modifications during test; extended A1 reports 8 sold and 4 open, A2 reports 40 received, 8 dispatched, 32 stock and 2 movements | IT architecture / zero core schema changes |

```sh
python3 database/06_architecture_validation.py
python3 database/07_partner_interface_validation.py
```

See [architecture log](database/test_results/architecture_validation.txt) and [partner interface log](database/test_results/partner_interface_validation.txt). The CSV acceptance rate 1/3 is a deliberately synthetic test result, not a measured real partner KPI. The architecture tests establish functional extensibility, not independent deployable modules, production integration, throughput, concurrency or recovery.

## 10. Verification of AI-assisted outputs (Aufgabe 7c)

The project checks process logic, ER cardinalities against SQLite foreign keys, booking constraints through boundary cases, and SQL outputs through independent expected values. The growth scenario additionally verifies partial sales, cancelled reservations, transfer accounting, inactive months and cumulative stock reconciliation. These are reproducible technical checks; they do not establish the validity of fictional business assumptions or replace personal reflection on AI usage.


### Supporting documentation

- [Modelling assumptions](docs/grundannahmen.md)
- [ER integrity and cardinalities](docs/er_integritaet.md)
- [SQL methodology and interpretation](docs/sql_analysen.md)
- [Architecture principles and governance](docs/architekturprinzipien.md)
- [Personally confirmed critical AI reflection](docs/ki_reflexion.md)
- [Final artifact upload manifest and verification hashes](docs/final_upload_manifest.md)
- [Runtime validation record](docs/runtime_validation.md)

The independent decisions and AI usage in the reflection were confirmed by the project owner; this does not replace the separate AI declaration or personally narrated German presentation. The owner must review the AI declaration and personal narration before submission.

## 11. Project Limitations

This implementation is an academic prototype rather than a production-ready enterprise system.

Important limitations include:

- Fictional test data
- One region and warehouse represented in the initial dataset
- Limited transaction volumes
- No implemented external partner APIs
- No production deployment or performance testing
- Business rules validated for the implemented test scenarios, not every possible operational exception

The purpose is to demonstrate the feasibility of the proposed information system and support the analysis of Zweitbau's growth requirements.

## 12. Academic Context

Developed as an individual case project for the course **Informations- und Kommunikationstechnologien (IKT)** at the University of St. Gallen, Autumn Semester 2026.

The Zweitbau business case and academic requirements originate from the course assignment *Cases-IKT-HS2026.pdf*.

All company records and transactions used in the implementation are fictional and intended exclusively for educational purposes.
### Reservation integrity (release verification)
See [business assumptions](docs/grundannahmen.md), [ER integrity rules](docs/er_integritaet.md), and `database/test_reservation_integrity.py`. No changes to entities, attributes, foreign keys, GV1–GV5 or A1/A2. Exact source equivalence and local execution were recorded; 15 manifest artifacts and sizes verified on the remote branch. Independent re-hashing of the remote binary artifacts was not performed.

Current release candidate: [56-slide presentation](presentation/Zweitbau_CaseC_final_geprueft.pptx). See [artifact manifest](docs/final_upload_manifest.md).
