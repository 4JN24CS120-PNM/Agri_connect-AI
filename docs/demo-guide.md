# AgriConnect AI — Complete 5-Role & 38-Problem Demonstration Guide

This guide provides an end-to-end walkthrough for judges, evaluators, and developers to test every module of **AgriConnect AI — The Intelligent Farmer-to-Market Direct Trading, Buyer Protection & Logistics Platform**.

---

## 1. Demo Credentials Summary (All 5 Roles)

All accounts are pre-seeded in the database with instant 1-click login buttons on the `/login` screen:

| Role | Entity / User Name | Email | Password | Primary Capabilities |
|---|---|---|---|---|
| **Farmer** | Ravi Kumar (5.5 Acres) | `farmer@agriconnect.demo` | `Demo@123` | Direct listings, live auction acceptance, handover OTP, collective selling, reward points, data export |
| **Buyer 1** | Rajesh Wholesale Mandi | `buyer1@agriconnect.demo` | `Demo@123` | Live bidding, escrow deposits, digital pickup pass & 6-digit handover OTP |
| **Buyer 2** | FreshGreens Organics | `buyer2@agriconnect.demo` | `Demo@123` | Competitive bidding, bulk procurement |
| **Transport Provider** | Suresh Kisan Freight | `transport@agriconnect.demo` | `Demo@123` | Fleet dispatch, submitting freight quotes, route stage updates, damage logging |
| **Storage Provider** | Kolar Cold Storage Hub | `storage@agriconnect.demo` | `Demo@123` | Warehouse capacity management, temperature controls, slot booking confirmations |
| **Administrator** | Superuser Admin | `admin@agriconnect.demo` | `Demo@123` | Platform oversight, dispute redressal, certificate audit, trade audit logs |

---

## 2. 7-Scenario Evaluator Walkthrough

### Scenario 1: Real-Time Live Bidding & Auction Room (Socket.IO)
1. **Farmer View**:
   - Login with 1 click as **"🌾 Farmer (Ravi Kumar)"**.
   - Navigate to **"My Listings"** (`/farmer/listings`) or open the **Tomato (20 quintals)** listing (`/farmer/listings/1`).
   - Notice the current bids from Buyer A, Buyer B, and Buyer C (current top: ₹2,400).
2. **Buyer Live Bid**:
   - In a second browser tab (or incognito), log in as **"🏢 Wholesaler (Rajesh Mandi)"**.
   - Open `/buyer/listings/1`.
   - In the bidding box, submit a higher bid of **₹2,450/quintal**.
   - **Observe**: Without refreshing, the bid is instantly broadcast to the farmer and all connected buyers over WebSockets.
3. **Acceptance & Settlement**:
   - Switch to the Farmer tab and click **"Accept Bid"**.
   - The listing closes, and an immutable trade settlement receipt is created.

---

### Scenario 2: Buyer No-Show Protection & Physical Handover (Module 13 & 1)
1. **Farmer View**:
   - Go to **Trade History** (`/farmer/transactions`).
   - Notice the confirmed Tomato transaction (`REC-2026-TOM-881`).
   - Notice the **"Buyer No-Show & Handover Protection Active"** card.
   - Notice the two actions: **"Enter OTP"** and **"Report No-Show"**.
2. **Buyer Pickup Pass**:
   - In the Buyer tab, go to **Trade History** (`/buyer/transactions`).
   - Click **"Pickup OTP Pass"**.
   - The screen shows the 6-digit physical collection OTP: `582194` and a 24-hour grace window notice.
3. **Physical Verification**:
   - On the Farmer tab, click **"Enter OTP"**, enter `582194`, and click Confirm.
   - **Result**: Handover is verified, escrow payment released, and +100 reward points awarded to the farmer.
4. **No-Show Fallback (Alternative Flow)**:
   - If the buyer fails to show up within the 24-hour window, clicking **"Report Buyer No-Show"** immediately forfeits the buyer's 5% commitment deposit (₹1,725) directly to the farmer's wallet and alerts runner-up bidders with an immediate relisting offer.

---

### Scenario 3: Crop Lot QR Traceability & Digital Passport (Module 14 & 22)
1. In any browser tab (no login required), navigate to:
   `http://localhost:5173/traceability/QR-TOMATO-KOLAR-2026`
2. **Observe the Public Digital Passport**:
   - **Field & Cultivation Integrity**: Red loamy soil, Drip irrigation (Borewell), Natural Farming / ZBNF.
   - **Quality Score**: 94.5% Grade A purity.
   - **Interactive Farm-to-Fork Timeline**:
     - *Field Sowing*: Certified non-GMO seedlings + organic compost.
     - *Crop Care*: Bio-agent Trichoderma + neem oil IPM.
     - *Harvesting*: Breaker stage hand-picked sorting.
     - *Tamper-evident Packaging*: Vented crates with digital QR token.

---

### Scenario 4: Farmer Groups & Collective Selling (Module 15)
1. As Farmer Ravi Kumar, navigate to **Collective Groups** (`/farmer/groups`).
2. Notice the **Kolar Tomato Farmers Producer Group (FPO-KA-KLR-2026-88)**.
3. **Contribute Harvest**:
   - Click **"+ Pool Crop Harvest"**.
   - Add 20 quintals at ₹2,200 floor price.
4. **Settle Collective Sale**:
   - Click **"Settle Collective Payout"**.
   - Enter bulk realization from institutional buyer: `₹1,10,000`.
   - Click Disburse.
   - **Observe**: The platform algorithm automatically calculates each farmer's exact proportional payout based on `(Member Qty / Total Qty) * Total Revenue` with zero hidden cuts.

---

### Scenario 5: Transport Provider Fleet Hub (Module 7 & 24)
1. Log in with 1 click as **"🚚 Transporter (Suresh Logistics)"**.
2. You land on the **Transport Dashboard** (`/transport/dashboard`).
3. View available freight loads posted by farmers and wholesalers.
4. **Submit Carrier Quote**:
   - Click **"Submit Carrier Quote"** on an open request.
   - Enter vehicle type (Mini Truck / Refrigerated Van), quote amount, driver contact.
5. **Live Transit Checkpoints & Damage Reporting**:
   - Update live route status: *Picked Up* → *On Highway (NH-75 Toll)* → *Delivered*.
   - In case of transit accident, click **"Report Transit Damage"** to upload incident evidence and automatically file a grievance redressal ticket.

---

### Scenario 6: Cold Storage Warehouse Network (Module 4 & 18)
1. Log in with 1 click as **"❄️ Storage Hub (Kolar Cold Chain)"**.
2. You land on the **Storage Dashboard** (`/storage/dashboard`).
3. View the live capacity gauge (320 Tonnes available of 500 Tonnes total), climate controls (4.0°C / 85% RH), and active farmer bookings.
4. Switch to Farmer tab and visit **Cold Storage** (`/storage`).
5. Choose a facility and book 30 quintals for 21 days: the automated micro-billing calculator computes exact storage charges.

---

### Scenario 7: Support, Dispute Redressal & Farmer Data Export (Module 37 & 38)
1. **File a Grievance**:
   - Visit `/support` and file a dispute under *Payment Delays*, *Transit Damage*, or *Quality Disputes*.
2. **Admin Resolution**:
   - Switch to Administrator (`admin@agriconnect.demo`).
   - Open `/support` to view all platform disputes and resolve them with official ombudsman findings.
3. **Data Privacy & Portability (Module 37)**:
   - As Farmer Ravi Kumar, visit `/farmer/profile` (`/settings`).
   - Scroll to **Module 37: Data Privacy & Portability**.
   - Click **"📥 Download Complete Data (JSON)"** to download full profile, listings, and trade history.
   - Click **"📊 Download Sales Statement (CSV)"** to export bank-ready sales ledgers.
