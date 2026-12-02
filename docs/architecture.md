# AgriConnect AI — System Architecture & Design Specification

## 1. High-Level Architectural Overview

AgriConnect AI is an intelligent farmer-to-market direct trading and competitive bidding platform designed to empower agricultural producers with disintermediated price discovery, real-time live auctions, official Mandi price intelligence, and multilingual AI assistance.

```mermaid
graph TD
    Client["Client Layer (React + Vite + Tailwind CSS + Web Speech API)"]
    Gateway["Reverse Proxy & Socket Gateway (ASGI / Port 8000)"]
    FastAPI["FastAPI Application Server"]
    SocketIO["Socket.IO Real-Time Server (Rooms per Listing)"]
    ORM["SQLAlchemy ORM Data Access Layer"]
    DB[(PostgreSQL / SQLite Storage Engine)]
    AIEngine["AgriConnect Local AI Service (Ollama qwen2.5:3b)"]
    Agmarknet["Agmarknet & data.gov.in Price Ingestion Engine"]

    Client <-->|REST API JSON| Gateway
    Client <-->|WebSocket Events| SocketIO
    Gateway --> FastAPI
    FastAPI --> ORM
    SocketIO --> ORM
    ORM --> DB
    FastAPI --> AIEngine
    FastAPI --> Agmarknet
    AIEngine -.->|Fetches Listings, Bids & Mandi Context| ORM
```

---

## 2. Component Design

### 2.1 Frontend Architecture
- **Framework**: React.js with Vite 6
- **Routing**: React Router DOM (Role-aware guarded routes for Farmer, Buyer, Admin)
- **State & Context**:
  - `AuthContext`: Manages JWT tokens, session persistence in localStorage, and socket room connections.
  - `LanguageContext`: Dynamic multilingual translation supporting 22 Indian scheduled languages (full native translations for English, Kannada, and Hindi).
- **Real-Time Communication**: Socket.IO client subscribed to listing-specific rooms (`listing_{id}`) for zero-refresh bid updates.
- **Voice Abstraction**: Browser Web Speech API (`SpeechRecognition` for STT and `SpeechSynthesis` for TTS) with fallback.

### 2.2 Backend Architecture
- **Framework**: FastAPI (Python 3.13)
- **Real-Time Engine**: Python-SocketIO (ASGI mode, integrated with FastAPI lifecycle)
- **Security & Cryptography**:
  - Direct bcrypt hashing with salt generation for password security.
  - Python-Jose for stateless HS256 JWT access tokens.
  - Role-based authorization dependencies (`require_farmer`, `require_buyer`, `require_admin`).
- **Database Abstraction**:
  - SQLAlchemy ORM 2.0 with connection pooling.
  - Native PostgreSQL support for production deployments, with automated SQLite fallback for local developer setups.

### 2.3 Real-Time Bidding Workflow
1. Farmer creates listing -> Status `OPEN`.
2. Buyers open the listing page -> Client joins Socket.IO room `listing_{id}`.
3. Buyer places competitive bid -> Backend verifies listing is open, buyer != farmer, bid >= floor price, and bid > current highest bid.
4. Database saves the bid record as source of truth.
5. Socket.IO broadcasts `new_bid` payload to the room.
6. All connected buyers and the farmer see the updated leaderboard without refreshing.
7. Farmer accepts winning bid -> Atomic transaction closes listing, rejects competitors, generates unique digitally signed receipt (`AGRI-TXN-YYYYMMDD-XXXXXX`), credits +100 loyalty points, and broadcasts closure.

### 2.4 Financial & Escrow Architecture
- Buyer prepaid wallet records all credit and debit transactions in `WalletTransaction`.
- Simulated sandbox payment flows isolate test funds and tag every transaction with `[DEMO PAYMENT]`.
- Farmer registrations and basic platform features remain 100% free with zero commission deductions.
