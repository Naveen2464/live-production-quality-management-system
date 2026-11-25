# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# NON-CONFORMANCE (NC) WORKFLOW & STATE MACHINE SPECIFICATION

**Version:** 1.0.0-enterprise  
**Module:** Quality Assurance & Continuous Improvement  

---

## 1. NC State Machine Architecture

```mermaid
stateDiagram-v2
    [*] --> OPEN : Production failure with nc_raised=true
    OPEN --> IN_PROGRESS : QE assigns & initiates RCA
    IN_PROGRESS --> UNDER_REVIEW : Technician completes rework
    UNDER_REVIEW --> IN_PROGRESS : Re-test fails / rework incomplete
    UNDER_REVIEW --> CLOSED : QE verifies compliance & submits closure notes
    CLOSED --> [*]
```

---

## 2. Transition Rules & Validations

1. **State: `OPEN`**
   - Automatically generated upon production test failure where `nc_raised = true`.
   - Generates unique ticket number: `NC-YYYY-XXXX` (e.g., `NC-2026-0042`).
2. **State: `IN_PROGRESS`**
   - Quality Engineer begins root cause investigation.
   - Assigned department and repair technician designated.
3. **State: `UNDER_REVIEW`**
   - Repair completed. Technician logs rework duration.
   - Motor staged for bench re-testing.
4. **State: `CLOSED`**
   - **Permission:** Strictly restricted to `Quality Engineer` and `Administrator`.
   - **Mandatory Requirements:** Requires non-empty `closure_notes` explaining resolution and proof of compliant re-test.
