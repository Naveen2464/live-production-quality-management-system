# OPERATOR & SUPERVISOR USER GUIDE
## Nidec Live Production & Quality Management System

---

## 1. Daily Production Data Entry (Operator Role)

1. **Access the Portal**: Open the application URL and ensure your role is set to `Operator`.
2. **Navigate to Production Entry**: Click the **"Production Entry"** tab on the navigation bar.
3. **Fill Motor Identification**:
   - **Date**: Auto-defaults to today's date.
   - **Work Order (WO Number)**: Enter the ERP manufacturing work order (e.g., `WO-2026-001`).
   - **Motor Serial Number**: Enter the tested unit barcode/serial (e.g., `9Y812044`).
   - **Physical Test Bench**: Select the dyno rig used (e.g., `M-101 Dyno Alpha`).
4. **Select Production Parameters**:
   - Select the motor **Frame Profile** (e.g., `1848E`, `UL-16`, `L-12`).
   - Select the active **Shift** (`Shift A`, `Shift B`, `Shift C`, or `GEN`).
   - Select the client **Customer** (`CAT`, `MAXWATT`, `STERLING`).
   - Select the designated **Supervisor** (`Sachin B S`).
5. **Log Stage Durations (in Minutes)**:
   - Enter **Static Testing Time** (min).
   - Enter **Mounting Time** (min).
   - Enter **Rotational Run Testing Time** (min).
   - Enter **Dismantling Time** (min).
   - *Notice*: The live KPI banner at the top immediately displays the cumulative Total Testing Time and Cycle Time in hours.
6. **Evaluate Test Outcome**:
   - Set **Test Result** to `PASS` or `FAIL`.
   - If deviations or mechanical/electrical defects occurred:
     - Check **"Non-Conformance Raised"**.
     - An alert section will expand prompting for **Rework Hours** (e.g., `1.5` hrs), **Defect Category**, and **NC Description**.
7. **Submit Record**: Click **"Submit Production Record"**. The record is committed and sent to the supervisor queue with status `PENDING`.

---

## 2. Supervisor Production Approval (Supervisor Role)

1. **Switch Role**: Select `Supervisor` from the top header role switcher.
2. **Review Records Table**: Click the **"Production Records"** tab.
3. **Filter Pending Runs**: In the status dropdown filter, select `PENDING`.
4. **Approve or Reject**:
   - To approve: Click the green **"Approve"** button. The record transitions to `APPROVED`.
   - To reject: Click the red **"Reject"** button. A modal opens requiring a mandatory rejection reason (e.g., "Mounting time exceeds permissible standard; recalibration required").
