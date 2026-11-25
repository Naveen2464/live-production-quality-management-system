# DATABASE SCHEMA SPECIFICATION
## Nidec Live Production & Quality Management System

---

## 1. Relational Entity-Relationship Diagram

```mermaid
erDiagram
    ROLES ||--o{ USERS : "assigned to"
    MACHINES ||--o{ PRODUCTION_RECORDS : "tested on"
    FRAMES ||--o{ PRODUCTION_RECORDS : "profiles"
    SHIFTS ||--o{ PRODUCTION_RECORDS : "scheduled during"
    CUSTOMERS ||--o{ PRODUCTION_RECORDS : "manufactured for"
    USERS ||--o{ PRODUCTION_RECORDS : "operated by"
    USERS ||--o{ PRODUCTION_RECORDS : "supervised by"

    PRODUCTION_RECORDS ||--o{ QUALITY_RECORDS : "defect observed in"
    MACHINES ||--o{ QUALITY_RECORDS : "occurred at"
    USERS ||--o{ QUALITY_RECORDS : "logged by"

    QUALITY_RECORDS ||--o| NC_RECORDS : "formalized into"
    PRODUCTION_RECORDS ||--o{ NC_RECORDS : "references"
    MACHINES ||--o{ NC_RECORDS : "rig"
    USERS ||--o{ NC_RECORDS : "assigned QE"

    NC_RECORDS ||--o{ REWORK_RECORDS : "repaired via"
    PRODUCTION_RECORDS ||--o{ REWORK_RECORDS : "linked run"
    USERS ||--o{ REWORK_RECORDS : "technician"
```

---

## 2. Table Specifications

### 2.1 `production_records` (Core Motor Testing Fact Table)
| Column | Type | Nullable | Description |
| :--- | :--- | :--- | :--- |
| `id` | `SERIAL PRIMARY KEY` | NO | Unique test run identifier |
| `date` | `DATE` | NO | Execution date |
| `wo_number` | `VARCHAR(100)` | YES | Manufacturing Work Order Number |
| `motor_serial_number`| `VARCHAR(100)` | YES | Physical motor serial number |
| `machine_id` | `INTEGER REFERENCES machines(id)` | NO | Physical test bench rig |
| `frame_id` | `INTEGER REFERENCES frames(id)` | NO | Motor frame code profile |
| `shift_id` | `INTEGER REFERENCES shifts(id)` | NO | Shift (A, B, C, GEN) |
| `customer_id` | `INTEGER REFERENCES customers(id)`| NO | Purchasing client |
| `operator_id` | `INTEGER REFERENCES users(id)` | NO | Operating technician |
| `supervisor_id` | `INTEGER REFERENCES users(id)` | NO | Shift supervisor |
| `static_time` | `NUMERIC(10,2)` | NO | Static test duration (min) |
| `mounting_time` | `NUMERIC(10,2)` | NO | Mounting duration (min) |
| `rotational_time`| `NUMERIC(10,2)` | NO | Rotational run test duration (min) |
| `dismantling_time`| `NUMERIC(10,2)` | NO | Dismantling duration (min) |
| `total_testing_time`| `NUMERIC(10,2)` | NO | Sum of all testing stages (min) |
| `cycle_time_hours`| `NUMERIC(10,4)` | NO | Total duration in hours ($\text{min}/60$) |
| `test_result` | `VARCHAR(50)` | NO | PASS, FAIL, CONDITIONAL |
| `nc_raised` | `BOOLEAN` | NO | Whether NC defect was flagged |
| `rework_time` | `NUMERIC(10,2)` | NO | Cumulative rework minutes logged |
| `approval_status`| `VARCHAR(50)` | NO | PENDING, APPROVED, REJECTED |
| `approved_by_id`| `INTEGER REFERENCES users(id)` | YES | Supervisor who signed off |
| `approved_at` | `TIMESTAMP WITH TIME ZONE` | YES | Timestamp of approval |
| `rejection_reason`| `TEXT` | YES | Reason logged if rejected |
| `notes` | `TEXT` | YES | General observations |

### 2.2 `quality_records` & `nc_records` (Quality Governance)
- **`quality_records`**: Captures raw floor defect observations (`defect_description`, `defect_category`, `responsible_department`, `severity`, `rework_minutes`).
- **`nc_records`**: Formal non-conformance cases tracking investigation lifecycle (`nc_number`, `status: OPEN/IN_PROGRESS/UNDER_REVIEW/CLOSED`, `root_cause`, `corrective_action`, `preventive_action`, `closed_at`, `closure_notes`).

### 2.3 `rework_records` (Rectification Labor Tracking)
- Tracks individual rework repair tasks linked to NC tickets (`rework_minutes`, `rework_description`, `rework_done_by_id`, `verified_by_id`, `rework_status`).
