# Breathe ESG Data Integrations — SOURCES.md

This document outlines the real-world research behind our three ingestion formats and details what would break in a real deployment.

---

## 1. SAP Fuel & Procurement Data

### Real-world Research:
SAP stores material transactions in table `MSEG` (document segment) and `EKPO` (purchasing document item). Standard reports (such as transaction code ME2N or SE16 table browser) allow exports to flat tab-delimited files. Technical column headers represent standard SAP fields:
- `BUKRS`: Company Code (Buchungskreis)
- `WERKS`: Plant (Werk)
- `MENGE`: Quantity (Menge)
- `MEINS`: Base Unit of Measure (Mengeneinheit)
- `BUDAT`: Posting Date (Buchungsdatum)

### In our sample data:
`sap_fuel_procurement.csv` simulates a typical German SAP export. It includes plant numbers `1000` and `2000`, posting dates formatted as German strings (`DD.MM.YYYY`), German base units (`TO` for tons), and negative adjustments representing fuel returns.

### What would break in production:
- **SAP Customizations**: Many companies configure custom material fields (Z-fields like `ZZ_FUEL_TYPE`).
- **Language Configurations**: SAP column descriptions change dynamically depending on the login language (German `Werk` vs. English `Plant`). Our parser handles both technical names (`WERKS`) and common language mappings to mitigate this.

---

## 2. Utility Electricity Data

### Real-world Research:
Most commercial electricity portals (such as Pacific Gas and Electric, Duke Energy, or Consolidated Edison) allow corporate accounts to download historical billing lists as CSV files containing billing dates, consumption quantities in kilowatt-hours (kWh), meter identifiers, and invoice cost totals.

### In our sample data:
`utility_electricity.csv` includes PG&E-style headers (`account_number`, `meter_number`, `usage_kwh`, `read_type`). It features billing cycles that cross calendar months, an `ESTIMATED` reading type (which triggers a warning ValidationFlag in our system), and a large outlier usage record (to test quality limit thresholds).

### What would break in production:
- **Format Shifts**: Utilities frequently update billing portal export formats.
- **Multiple Meters**: A single invoice may bundle fifty different sub-meters. Our schema tracks `facility_code` as the specific `meter_number` to ensure correct localization.

---

## 3. Travel Platform Data

### Real-world Research:
Corporate travel services (e.g. SAP Concur or Navan) provide a **Standard Accounting Extract (SAE)**. This is a comprehensive flat file exported weekly/monthly containing all travel expense items. It includes flight origin/destination airport IATA codes (e.g., LHR, JFK), lodging room nights, and vehicle rental distance indicators.

### In our sample data:
`travel_concur_sae.csv` represents a typical Concur SAE line-item extract. It features flight cabin classes (`BUSINESS`, `ECONOMY`), taxi mileage, and flight rows where `trip_distance` is omitted. The platform handles these blanks by querying IATA codes against our coordinates database and applying the Haversine great-circle algorithm.

### What would break in production:
- **Airport Code Gaps**: Private airfields or regional airport codes might be absent from basic coordinate databases. Our system handles this by triggering a warning flag and applying a safe mileage fallback rather than crashing the pipeline.
