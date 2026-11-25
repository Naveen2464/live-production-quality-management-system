# MANAGEMENT DEMONSTRATION GUIDE
## Nidec Live Production & Quality Management System

This guide outlines step-by-step presentation scenarios for demonstrating the system to executive leadership, plant management, quality heads, and engineering directors.

---

## 1. System Startup for Live Demonstration

Open two terminal windows from the repository root:

### Terminal 1: Backend API Server
```bash
# Activate Python environment
.venv\Scripts\activate

# Launch FastAPI server with hot-reload
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
*Verification:* Navigate to `http://127.0.0.1:8000/docs` to show the Swagger API documentation.

### Terminal 2: React Web Application
```bash
cd frontend
npm run dev
```
*Verification:* Open `http://localhost:5173` in Google Chrome or Microsoft Edge.

---

## 2. Demonstration Scenarios

### Scenario 1: Shop-Floor Daily Production Entry (WO & Serial Numbers)
**Presenter Objective:** Demonstrate how operators quickly capture test bench results without manual paper logging.

1. Navigate to **Production Entry** (`/production`).
2. Select or enter:
   - **Date:** Today's date (defaults to current date).
   - **Shift:** `Shift A` (or `Shift B`).
   - **Work Order (WO) Number:** Enter `WO-2026-9041`.
   - **Motor Serial Number:** Enter `9Y812001`.
   - **Physical Test Bench:** Select `M-101 (Test Bed 01)`.
   - **Frame:** Select `1848E` (or `UL-16`).
   - **Customer:** Select `CAT` (Caterpillar).
   - **Operator & Supervisor:** Select from dropdowns (e.g. `sachin_bs`, `pradeep`).
3. Enter stage timings (in minutes):
   - **Static Testing Time (S):** `15.0`
   - **Mounting Time (M):** `20.0`
   - **Run Testing Time (R):** `45.0`
   - **Dismantling Time (D):** `15.0`
4. Notice real-time client calculation: Total Time = `95.00 min` (~`1.58 hrs`).
5. Leave "NC Raised" unchecked and click **Submit Production Record**.
6. **Key Point to Highlight:** Point out that the record immediately appears in the production log table below, showing both WO Number and Motor Serial Number.

---

### Scenario 2: Inline Quality Defect & Non-Conformance (NC) Raising
**Presenter Objective:** Demonstrate automatic linked Quality Record and NC ticket generation with atomic rollback guarantee.

1. In the **Production Entry** form, enter:
   - **WO Number:** `WO-2026-9042`
   - **Motor Serial Number:** `9Y812002`
   - **Physical Test Bench:** `M-101`
   - **Stage Timings:** S = `10`, M = `15`, R = `30`, D = `10` (Total: `65 min`).
2. Toggle the switch: **"Non-Conformance (NC) Observed?"** $\to$ **YES**.
3. Notice that the inline NC capture fields expand:
   - **Defect Category:** Select `MECHANICAL` (or `ELECTRICAL`).
   - **Rework Hours:** Enter `1.5` (Note: Highlight to management that this automatically converts to 90 minutes in database and reporting).
   - **NC Description:** Enter `High vibration observed during run test on drive-end bearing`.
4. Click **Submit Production Record**.
5. Navigate to **Quality / NC Tracking** (`/quality`).
6. **Key Point to Highlight:** 
   - Point out that an NC Ticket (e.g., `NC-2026-0008`) was **automatically created** with status `OPEN`.
   - Show that it is strictly linked to Motor `9Y812002` and WO `WO-2026-9042`.
   - Show that 90 rework minutes are pre-allocated.

---

### Scenario 3: Real-Time Dashboards & Analytics
**Presenter Objective:** Show executives instant shop-floor visibility across Production, Quality, and Machine Performance.

1. Navigate to **Dashboard Overview** (`/dashboard`).
2. Review **Dashboard 1: Production Overview**:
   - Total Motors Tested, Total Production Run Hours, Shift-wise distribution chart.
3. Review **Dashboard 2: Quality Overview**:
   - Total NCs, Open vs. Closed tickets, Defect category breakdown bar chart, Rework minutes trend.
4. Review **Dashboard 3: Machine Performance**:
   - Machine comparison chart comparing throughput and average cycle times between `M-101`, `M-102`, etc.
5. **Key Point to Highlight:** Data updates in real time without refreshing the page via WebSocket feed.

---

### Scenario 4: Historical Excel Data Migration Engine
**Presenter Objective:** Show plant management how legacy Excel files (`Production(2).xlsx` and `Quality(NC's tracking)(2).xlsx`) are safely audited and migrated.

1. Navigate to **Data Import** (`/import`).
2. Select File Type: `Production Records`.
3. Select `Production(2).xlsx` from the sample folder and click **Validate File (Dry-Run)**.
4. **Key Point to Highlight:**
   - The engine validates all 249 rows in seconds.
   - 248 records pass validation.
   - Row 227 (`LJS3FC26J00017`) is accurately flagged as a duplicate run on `2026-09-29`.
   - Point out that no data is written to the database until management approves the commit.

---

### Scenario 5: Microsoft Power BI Executive Reporting
**Presenter Objective:** Demonstrate star-schema analytics for C-level leadership.

1. Open Power BI Desktop or present the pre-configured views in `docs/phase6_star_schema.md`.
2. Highlight the 11 optimized PostgreSQL reporting views:
   - Fact tables: `vw_fact_production`, `vw_fact_quality`, `vw_fact_rework`.
   - Dimension tables: Machine, Frame, Customer, Shift, Date, Defect Category, Status.
3. Show key DAX KPIs:
   - `First Pass Yield (FPY) %` = $\frac{\text{Conforming Motors}}{\text{Total Motors Tested}} \times 100$
   - `OEE Cycle Efficiency %`
   - `Rework Hours per Motor`
