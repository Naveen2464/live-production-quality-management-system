# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# SHOP-FLOOR PRODUCTION USER GUIDE

**Version:** 1.0.0-enterprise  
**Audience:** Test Bench Operators & Shift Supervisors  

---

## 1. Daily Motor Testing Workflow

1. **Login:**
   - Open system URL in browser (`http://<company-ip>/`).
   - Log in with operator credentials.
2. **Access Production Entry:**
   - Navigate to the **Production Entry** tab.
3. **Fill In Work Order & Motor Details:**
   - **Work Order Number:** Enter assigned SAP/ERP WO (e.g., `WO-10842`).
   - **Motor Serial Number:** Scan or enter barcode serial (e.g., `MOT-48201`).
   - **Test Bench:** Select physical bench (e.g., `M-101 - Dyno Alpha`).
   - **Motor Frame:** Select company frame (`1848E`, `UL-16`, `L-12`, `LSA53.1 XL11`, `LSA55.3 ZL18`).
   - **Customer:** Select client (`CAT`, `MAXWATT`, `STERLING`).
   - **Shift:** Select active shift (`A`, `B`, `C`, `GEN`).
4. **Enter Stage Timings (Minutes):**
   - **Static Test Time:** Duration of insulation and winding tests.
   - **Mounting Time:** Mechanical bed coupling time.
   - **Run Test Time:** Full load dynamic rotation testing time.
   - **Dismantling Time:** Decoupling and bed clearing time.
   *Total testing time and cycle time (hours) calculate automatically.*
5. **Test Outcome:**
   - If motor meets all specifications: Select **Pass**.
   - If anomalies are observed: Select **Fail** and toggle **Raise NC**.
6. **Submit:**
   - Click **Submit Production Record**. Record immediately updates the shop-floor live table and supervisory approval queue.
