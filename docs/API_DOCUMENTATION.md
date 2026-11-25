# REST API DOCUMENTATION
## Nidec Live Production & Quality Management System

Base URL: `/api/v1`

---

## 1. Master Data Endpoints (`/master`)

### `GET /api/v1/master/dropdowns`
- **Description**: Returns all cached master entities required to render form dropdowns.
- **Response**:
  ```json
  {
    "machines": [{"id": 1, "label": "M-101 - Test Bed 01 - Dyno Alpha"}],
    "frames": [{"id": 8, "label": "1848E - Frame 1848E"}],
    "shifts": [{"id": 4, "label": "GEN (08:30 - 17:00)"}],
    "customers": [{"id": 6, "label": "CAT - Caterpillar Inc. (CAT)"}],
    "operators": [{"id": 7, "label": "Pradeep (Test Bed Operations)"}],
    "supervisors": [{"id": 6, "label": "Sachin B S (Production Supervision)"}]
  }
  ```

---

## 2. Production Endpoints (`/production`)

### `POST /api/v1/production/`
- **Description**: Submits a new motor testing record. Automatically creates linked Quality & NC records if `nc_raised = True`.
- **Request Body**:
  ```json
  {
    "date": "2026-11-25",
    "wo_number": "WO-2026-0089",
    "motor_serial_number": "9Y812044",
    "machine_id": 1,
    "frame_id": 8,
    "shift_id": 1,
    "customer_id": 6,
    "operator_id": 7,
    "supervisor_id": 6,
    "static_time": 45.0,
    "mounting_time": 60.0,
    "rotational_time": 40.0,
    "dismantling_time": 35.0,
    "test_result": "PASS",
    "nc_raised": false,
    "notes": "Optimal vibration signature"
  }
  ```
- **Response**: Status `201 Created` with full calculated `total_testing_time` (180.0) and `cycle_time_hours` (3.0).

### `GET /api/v1/production/`
- **Description**: Paginated query of production records.
- **Parameters**: `page`, `page_size`, `search`, `machine_id`, `shift_id`, `customer_id`, `start_date`, `end_date`, `approval_status`.

### `PUT /api/v1/production/{record_id}/approval`
- **Description**: Supervisor sign-off.
- **Request Body**:
  ```json
  {
    "action": "APPROVE",
    "supervisor_id": 6,
    "rejection_reason": null
  }
  ```

---

## 3. Quality & NC Endpoints (`/quality`)

- `POST /api/v1/quality/defect`: Directly logs defect and creates formal NC ticket.
- `GET /api/v1/quality/nc`: Lists NC tickets with filtering by status (`OPEN`, `CLOSED`, etc.) and severity.
- `PUT /api/v1/quality/nc/{nc_id}/status`: Advances NC workflow status with RBAC enforcement (only QE/Admin can close).
- `POST /api/v1/quality/rework`: Logs rework labor minutes against an NC ticket.

---

## 4. Excel Migration Endpoints (`/migration`)

- `POST /api/v1/migration/validate`: Multi-format workbook upload; returns validation preview and rejected row breakdown.
- `POST /api/v1/migration/confirm`: Commits valid records to the database within an atomic transaction.
- `GET /api/v1/migration/history`: Returns audit history of all import jobs.
- `GET /api/v1/migration/export/production`: Exports filtered operational records to formatted Excel workbook.
