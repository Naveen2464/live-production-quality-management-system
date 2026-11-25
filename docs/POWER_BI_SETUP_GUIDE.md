# POWER BI SETUP & STAR SCHEMA GUIDE
## Nidec Live Production & Quality Management System

---

## 1. Star Schema Reporting Architecture

To maximize DAX speed and decouple reporting queries from production writes, Power BI connects exclusively to 11 pre-compiled PostgreSQL reporting views:

```
[vw_dim_date]           ──(1:*)──> [vw_fact_production]
[vw_dim_machine]        ──(1:*)──> [vw_fact_production]
[vw_dim_customer]       ──(1:*)──> [vw_fact_production]
[vw_dim_frame]          ──(1:*)──> [vw_fact_production]
[vw_dim_shift]          ──(1:*)──> [vw_fact_production]
[vw_dim_personnel]      ──(1:*)──> [vw_fact_production]

[vw_dim_date]           ──(1:*)──> [vw_fact_quality_nc]
[vw_dim_machine]        ──(1:*)──> [vw_fact_quality_nc]
[vw_dim_defect_category]──(1:*)──> [vw_fact_quality_nc]
[vw_dim_severity]       ──(1:*)──> [vw_fact_quality_nc]

[vw_fact_quality_nc]    ──(1:*)──> [vw_fact_rework]
```

---

## 2. Storage Mode: Import vs. DirectQuery

- **Import Mode (Recommended for Executive Presentations)**:
  - High in-memory columnar compression using the Microsoft VertiPaq engine.
  - Sub-second DAX execution across millions of rows.
  - Scheduled refresh configured via On-Premises Data Gateway at shift turnovers (06:30, 14:30, 22:30).
- **DirectQuery Mode (Supported for Live Floor Displays)**:
  - Enabled by 1/0 integer indicator flags (`is_pass`, `is_approved`, `is_closed`), eliminating string evaluations over the network.

---

## 3. Core DAX Measures (16 Total)

Refer to [powerbi/dax/phase6_dax_measures.dax](file:///c:/Users/navee/OneDrive/Desktop/nidec/powerbi/dax/phase6_dax_measures.dax) for complete DAX formulas, including `[Total Production Runs]`, `[Production Pass Rate]`, `[Average Cycle Time]`, `[Total Non-Conformances]`, `[NC Rate]`, `[Total Rework Minutes]`, and `[Monthly Production Growth]`.
