# Breathe ESG Data Architecture — MODEL.md

This document outlines the database schema design, normalization strategies, and design decisions for the Breathe ESG Tech Intern Assignment platform.

## Relational Entity Diagram (Conceptual)

```
+--------------+        +-------------------+
|    Tenant    |<-------| PlantCodeMapping  |
+--------------+        +-------------------+
       ^
       |
+--------------+        +-------------------+
|     User     |        |   UnitConversion  |
+--------------+        +-------------------+
       ^
       |
+--------------+        +-------------------+
|  DataSource  |        |  EmissionFactor   |
+--------------+        +-------------------+
       ^
       |
+--------------+
|IngestionBatch|
+--------------+
       ^
       |
+--------------+        +-------------------+
|EmissionRecord|<-------|  ValidationFlag   |
+--------------+        +-------------------+
       ^
       |
+--------------+
|   AuditLog   |
+--------------+
```

---

## 1. Multi-Tenancy & Isolation

We implement **logical multi-tenancy** using a foreign key connection on all primary models (`User`, `DataSource`, `IngestionBatch`, `EmissionRecord`, and `AuditLog`) pointing to a parent `Tenant` model.
- **Security Check**: Every Django Viewset filters queries using `self.request.user.tenant`. This ensures complete data isolation at the ORM layer.
- **UUID Keys**: We utilize UUID4 keys for primary identifiers instead of sequential autoincrement integers. This prevents external enumeration attacks and details leaking across client boundaries.

---

## 2. Ingestion & Data Lineage Models

### `DataSource`
Defines an active connection configuration:
- `source_type`: Choice between `sap`, `utility`, and `travel`.
- `config`: A JSON field containing connection metadata (e.g. delimiters, column offsets, currency codes).

### `IngestionBatch`
Tracks the exact lifecycle of an uploaded data layer:
- `file_hash`: A SHA-256 fingerprint generated during upload. This prevents analysts from duplicating the same dataset.
- `original_filename` & `file`: Raw data files are written to cloud storage (or server media folders), retaining the untouched "source of truth" for audit logs.

---

## 3. Core Table: `EmissionRecord`

The central registry of carbon accounting. Each row in an ingested file translates into an `EmissionRecord` containing both raw inputs and normalized metrics.

### Key Auditing Fields:
- `source_row_number`: Exact line coordinate of the entry in the raw file.
- `raw_data`: Complete original file row stored directly as a JSON key-value map. This ensures auditors can trace any calculated metric back to the raw source data in seconds.
- `raw_quantity` & `raw_unit` vs. `normalized_quantity` & `normalized_unit`: Dual records are preserved. We do not destroy raw evidence. We display the original units and our mathematical conversions side-by-side.
- `is_locked` (Audit Immutability): A boolean flag. Once an admin locks a record, the database layer prevents further edits. It is legally frozen for external review.
- `review_status`: State machine tracing row lifecycles: `PENDING` ➔ `APPROVED` / `REJECTED` / `FLAGGED`.

---

## 4. Quality Logs: `ValidationFlag`

Validation issues are stored in a dedicated `ValidationFlag` model linked via a Foreign Key:
- **Reasoning**: A single emission record may violate multiple business logic rules (e.g. negative quantity AND future date). Storing these in a separate model allows queryable filters (`FlagType`, `Severity`) rather than storing them in messy JSON strings.
- **Status Workflow**: Analysts can mark validation issues as resolved, storing their name, timestamp, and explanation (`resolution_note`).

---

## 5. Ledger Logs: `AuditLog`

An immutable transaction journal.
- **Fields**: Captures the performing analyst, action type (bulk approvals, manual updates, locking), IP address, and old vs new values.
- **Completeness**: Any update automatically calls the Django audit log generator, tracking field-level diffs.
