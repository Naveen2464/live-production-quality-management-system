# EXCEL MIGRATION & INGESTION GUIDE
## Nidec Live Production & Quality Management System

---

## 1. Supported File Formats

The Excel Migration Engine supports three distinct workbook templates:

1. **`Production(2).xlsx` (Historical Production Workbooks)**:
   - Evaluates stage timings ($S, M, R, D$), machine numbers, frames, shifts, customers, and approval flags.
   - Detects intra-sheet and cross-database duplicates on `(Machine, Date, Shift)`.
2. **`Quality(NC's tracking)(2).xlsx` (Historical Quality Workbooks)**:
   - Ingests defect logs and rework labor in minutes.
   - Normalizes and sanitizes typographical date formats (e.g. flagging impossible year numbers such as `20206`).
3. **`TEST BED DATA (1).xlsx` (New Daily Floor Format)**:
   - Parses multi-level hierarchical headers (`Cycle time (in Min)` parent header).
   - Ingests `WO Number`, `Motor Serial Number`, and converts `Rework hours` to minutes.

---

## 2. Validation & Pre-Commit Ingestion Workflow

```
[ Upload Excel File ] ──> [ Pandas Parsing & Type Validation ]
                                     │
               ┌─────────────────────┴─────────────────────┐
               ▼                                           ▼
      [ Valid Records ]                           [ Rejected Rows ]
               │                                           │
  [ Preview Confirmation Table ]             [ Download Errors CSV ]
               │                                           │
      [ User Confirms Commit ]                     [ Operator Fixes Rows ]
               │
  [ Atomic Transaction Commit ]
```

### Safety Principles:
- **Never Silently Discard**: Every rejected row includes row number, invalid field name, and specific error message.
- **Zero Ingestion Overwrites**: Existing database records are never modified or overwritten by import batches.
- **Atomic Rollback**: If a database error occurs during the commit phase, the entire batch rolls back cleanly.
