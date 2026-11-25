# SYSTEM ARCHITECTURE SPECIFICATION
## Nidec Live Production & Quality Management System

---

## 1. High-Level Architecture

The Nidec Live Production & Quality Management System employs a modular, decoupled 4-tier enterprise architecture designed for high availability, transaction safety, and sub-second analytics reporting.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            PRESENTATION TIER                                │
│   React 18 + Vite SPA | Recharts Analytics | Lucide Icons | Responsive UI   │
│   • Production Entry Form     • Quality Defect Form   • NC Lifecycle Board  │
│   • Production Table          • Excel Migration UI    • Dashboard Hub       │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ HTTPS / REST & WebSocket
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            APPLICATION TIER                                 │
│   Python 3.14+ | FastAPI REST API | Asynchronous WebSocket Push Server      │
│   • Production Service (Cycle-time validation, duplicate enforcement)       │
│   • Quality Service (Atomic NC ticketing, RCA/CAPA state transitions)       │
│   • Migration Engine (Pandas multi-format Excel validator & importer)       │
│   • WebSocket Manager (Real-time telemetry broadcast to floor dashboards)   │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ SQLAlchemy 2.0 ORM / Connection Pool
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                             DATA TIER                                       │
│   PostgreSQL 16 (Production) / SQLite Dev Fallback (Isolated Testing)       │
│   • 13 3NF Normalized Tables (ACID Transactions & Foreign-Key Constraints)  │
│   • Immutable Audit Logging (JSON previous/new state capture)               │
│   • Migration & Ingestion History Records                                   │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ Read-Only Dedicated Reporting User
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            ANALYTICS TIER                                   │
│   Microsoft Power BI Desktop / Service | Power Query (M) | VertiPaq / DAX   │
│   • 11 Star Schema Reporting Views (vw_fact_* & vw_dim_*)                   │
│   • 16 Pre-Calculated Business DAX Measures                                 │
│   • On-Premises Data Gateway Integration (Shift Handover Refresh Schedules) │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Architectural Boundaries & Data Flow

### A. Floor Production & Test-Bed Data Ingestion
1. Operator submits motor test run via React web form.
2. FastAPI validates payload via `ProductionRecordCreate` (Pydantic v2).
3. `ProductionService` executes backend calculation:
   $$\text{Total Testing Time} = \text{Static} + \text{Mounting} + \text{Rotational} + \text{Dismantling}$$
   $$\text{Cycle Time Hours} = \frac{\text{Total Testing Time}}{60.0}$$
4. Duplicate checking verifies no active conflicting record exists on that test bench for the date and shift.
5. If `NC = True`, the system initiates an atomic transaction that commits the production run, logs a `QualityRecord`, and generates an `NCRecord` (`NC-YYYY-XXXX`).
6. Broadcasts `PRODUCTION_RECORD_CREATED` WebSocket event to connected management dashboards.

### B. Analytical Star Schema & Power BI
1. Analytics queries are strictly isolated to compiled SQL views (`vw_fact_production`, `vw_fact_quality_nc`, `vw_fact_rework`, `vw_dim_*`).
2. Power BI connects via dedicated read-only role `nidec_reporting_user`.
3. VertiPaq in-memory columnar compression powers 5 report pages with zero locking impact on operational shop-floor database writes.
