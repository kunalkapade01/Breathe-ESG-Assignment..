# Breathe ESG Decision Log — DECISIONS.md

This document outlines key technical decisions made during development, justifying the chosen subset of scope, handling, and API layers.

## 1. Chosen Source Subsets & Boundary Justifications

### A. SAP Fuel and Procurement Data
- **Chosen Format**: Tab-separated flat files (`.csv`/`.tsv` exports from transaction SE16).
- **Justification**: Although SAP offers complex BAPIs and OData services, client corporate IT departments typically restrict direct third-party network access. The most common onboarding path involves exporting a flat ledger file.
- **Scope Handled**: Fuel purchases (`MENGE` and `MEINS` units) mapped to Scope 1 Stationary or Mobile Combustion based on German/English material text indicators (`Erdgas`, `Diesel Kraftstoff`).
- **Ignored**: Financial currency valuations (`WAERS`) and tax calculations are ignored as they carry zero direct relevance to GHG protocol computations.

### B. Utility Electricity Data
- **Chosen Format**: Portal billing CSV history downloads (e.g. ConEd/PG&E exports).
- **Justification**: Invoices are available as PDFs or portal CSV summaries. PDFs require fragile OCR/Text extraction layers which break frequently. Portal CSV downloads are standard, deterministic, and highly reliable.
- **Scope Handled**: Monthly consumption `usage_kwh` and estimation markers.
- **Ignored**: Demand peak metrics (`demand_kw`) and utility service tariff plans are logged but excluded from the emission calculations.

### C. Corporate Travel Platform Data
- **Chosen Format**: Concur Standard Accounting Extract (SAE v3 CSV format).
- **Justification**: Concur SAE is the gold standard for enterprise travel expense reports.
- **Scope Handled**: Air trips (`AIR`), lodging (`HOTEL`), and vehicle ground transportation (`TAXI`/`CAR_RENTAL`). Missing flight distances are solved programmatically using airport coordinates (JFK, LHR) and a high-precision Haversine algorithm.
- **Ignored**: Meal receipts and ancillary travel expenditures.

---

## 2. Technical Compromises & System Architecture

- **Token Authentication**: Django token auth was chosen over JWT. Given the prototype's requirements, Django's native token structure simplifies deployment and guarantees DB-level session control.
- **Synchronous File Processing**: Files are parsed synchronously in the request loop. For prototypes with files under 10k rows, processing is completed in <500ms, making async celery tasks unnecessary overhead.
- **DEFRA 2024 Conversion Factors**: Conversions map to DEFRA 2024 standards. We implement global fallbacks when country-specific grid metrics are absent.

---

## 3. Product Manager Questions (If we could ask)

1. **Prorating Billing Cycles**: Utility invoices rarely align with calendar months (e.g. Jan 15 to Feb 13). Should the platform prorate calculations daily to allocate carbon weights to exact calendar months, or is storing billing periods as-is acceptable? (Currently stored as-is).
2. **Re-calculating Locked Data**: If standard DEFRA emission factors change retroactively, do we re-calculate historical locked records, or do locked records remain legally frozen forever? (Currently legally frozen).
