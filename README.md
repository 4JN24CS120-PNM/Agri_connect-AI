# AgriConnect AI — Complete 5-Role Agricultural Marketplace & Farmer Protection Platform

> **AgriConnect AI** connects agricultural producers directly with wholesale buyers, food processors, transport carriers, and cold storage warehouses through real-time competitive live bidding, official Agmarknet price intelligence, Buyer No-Show Protection, Crop Lot QR Traceability, Collective Group Selling, and multilingual AI assistance.

---

## 🌟 5 User Roles & Core Capabilities

| Role | Entity / User | Primary Capabilities |
|---|---|---|
| **🌾 Farmer** | Ravi Kumar (5.5 Acres) | Direct crop listings, live auction acceptance, handover OTP verification, collective selling, loyalty rewards, personal data export (JSON/CSV) |
| **🏢 Wholesaler Buyer** | Rajesh Wholesale Mandi | Real-time live bidding, prepaid wallet escrow, digital pickup pass, 6-digit handover collection OTP |
| **🛒 Retail Buyer** | FreshGreens Organics | Quality inspection, direct farm sourcing, contract bidding |
| **🚚 Transport Provider** | Suresh Kisan Freight | Fleet dispatch, freight bidding, live checkpoint stage updates, damage incident reporting |
| **❄️ Storage Provider** | Kolar Cold Storage Hub | Warehouse capacity management, climate controls, farmer booking confirmations |
| **🛡️ Administrator** | Platform Superuser | Dispute grievance redressal, certificate verification, platform analytics, audit logging |

---

## 🚀 Key 38-Problem Solution Modules

1. **Buyer No-Show & Handover Protection (Module 13 & 1)**
   - Buyer locks a 5% commitment deposit in escrow upon winning an auction.
   - 24-hour physical collection grace period with live timer.
   - Dual-verification: Buyer receives a 6-digit OTP to show the farmer at the farm gate.
   - If the buyer fails to show up, the farmer clicks **"Report Buyer No-Show"** to forfeit the 5% deposit directly into the farmer's wallet and alert runner-up bidders.

2. **Crop Lot QR Traceability & Digital Passports (Module 14 & 22)**
   - Every crop batch generates a unique cryptographic QR token (e.g. `/traceability/QR-TOMATO-KOLAR-2026`).
   - Public farm-to-fork visual timeline: Field Sowing → Crop Care (Trichoderma & Neem IPM) → Harvest & Grading → Tamper-Evident Packaging.
   - Soil profile, irrigation source, and residue test disclosures.

3. **Farmer Groups & Collective Selling (Module 15)**
   - Enables smallholders to pool harvest lots to fulfill large institutional contracts.
   - Member contribution tracking with transparent mathematical settlement formula:
     $$\text{Farmer Payout} = \left(\frac{\text{Member Contributed Quantity}}{\text{Total Pooled Quantity}}\right) \times \text{Total Realized Revenue}$$
   - Zero middleman deductions or opaque commission cuts.

4. **Transport Provider & Freight Logistics (Module 7 & 24)**
   - Farmers and buyers post freight loads; verified carriers submit competitive quotes.
   - Live route tracking: *Assigned* → *Picked Up* → *On Route (NH-75 Toll)* → *Delivered*.
   - Transit damage reporting with photographic evidence and automatic dispute filing.

5. **Cold Storage Warehouse Network (Module 4 & 18)**
   - Nearby cold chains and dry warehouses publish real-time available capacity.
   - Micro-billing calculator based on quintals and storage duration ($₹1.80/\text{qtl}/\text{day}$).
   - Prevents distress selling during seasonal market gluts.

6. **Support & Dispute Grievance Redressal (Module 38)**
   - Structured grievance center for payment delays, transit damage, weighment discrepancies, and quality disputes.
   - 24-hour SLA resolution with administrative redressal portal.

7. **Farmer Data Privacy & Portability (Module 37)**
   - 1-click personal data export in machine-readable JSON format.
   - 1-click bank-ready tax and sales statement in CSV format.

8. **Agmarknet & data.gov.in Market Price Intelligence**
   - Live price trends across regional APMC Mandis (Modal, Min, Max).
   - Net realization calculator factoring in logistics costs.

9. **Multilingual Agri AI Voice Assistant**
   - Context-aware chatbot with 22 Indian scheduled languages architecture.
   - Full support for **English**, **Kannada (ಕನ್ನಡ)**, and **Hindi (हिन्दी)** with Web Speech STT/TTS.

---

## 🏗️ Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite 6, Tailwind CSS, React Router v6, Socket.IO Client, Recharts, Lucide React, Axios, Web Speech API |
| **Backend** | Python 3.13, FastAPI, SQLAlchemy ORM, Pydantic v2, Python-SocketIO (ASGI), python-jose (JWT), bcrypt |
| **Database** | PostgreSQL with automated SQLite fallback for instant zero-dependency local runs |
| **AI & Speech** | Keyless Local Ollama LLM (`qwen2.5:3b` via `/api/chat` & SSE streaming), SQLAlchemy ORM backend tools, Web Speech STT/TTS |
| **Testing** | Pytest automated end-to-end integration tests |

---

## ⚡ Quick Start & Local Ollama Setup Guide

### 1. Install & Run Local Ollama AI (No API Key Required)
1. **Install Ollama**: Download and install Ollama from [https://ollama.com/download](https://ollama.com/download).
2. **Download the default AgriConnect local model**:
   ```bash
   ollama pull qwen2.5:3b
   ```
3. **Start the model / local Ollama server**:
   ```bash
   ollama run qwen2.5:3b
   ```
   *(Ollama listens on `http://localhost:11434`. Configure `OLLAMA_BASE_URL` and `OLLAMA_MODEL` in `backend/.env` if using a custom port or model.)*

### 2. Backend Setup
```bash
cd backend
pip install -r requirements.txt
python app/db/seed.py
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
*API docs live at `http://127.0.0.1:8000/docs` and Ollama health at `http://127.0.0.1:8000/api/ai/health`.*

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
*Frontend live at `http://localhost:5173`. Open `/assistant` to verify `"Powered by Ollama – Local AI"` shows `Connected` and responds to your prompts.*

### 4. Run Automated Tests
```bash
# In backend directory
python -m pytest tests/test_backend.py -v
```

---

## 🔑 Demo Logins

On the login page (`/login`), click any of the 6 quick-fill buttons:
- 🌾 **Farmer**: `farmer@agriconnect.demo` (Password: `Demo@123`)
- 🏢 **Wholesaler**: `buyer1@agriconnect.demo` (Password: `Demo@123`)
- 🛒 **Retail Buyer**: `buyer2@agriconnect.demo` (Password: `Demo@123`)
- 🚚 **Transporter**: `transport@agriconnect.demo` (Password: `Demo@123`)
- ❄️ **Storage Hub**: `storage@agriconnect.demo` (Password: `Demo@123`)
- 🛡️ **Administrator**: `admin@agriconnect.demo` (Password: `Demo@123`)
