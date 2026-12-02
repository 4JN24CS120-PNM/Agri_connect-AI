# AgriConnect AI — API & WebSocket Documentation

The AgriConnect AI backend exposes high-performance RESTful APIs built on FastAPI and real-time bid events over Socket.IO.

Interactive Swagger/OpenAPI documentation is available at:
`http://localhost:8000/docs` (or `/redoc`)

---

## 1. Authentication Endpoints (`/api/auth`)

### `POST /api/auth/register`
Register a new farmer, buyer, or admin user. Farmer registration is always 100% free.
- **Request Body**:
  ```json
  {
    "name": "Ravi Kumar",
    "mobile": "9876543210",
    "email": "farmer@agriconnect.demo",
    "password": "Password@123",
    "role": "FARMER",
    "preferred_language": "kn",
    "location": "Kolar, Karnataka",
    "farm_size_acres": 4.5,
    "primary_crops": "Tomato, Rice"
  }
  ```
- **Response**: JWT token object with user metadata.

### `POST /api/auth/login`
Authenticate with mobile number or email + password.
- **Request Body**:
  ```json
  {
    "mobile_or_email": "farmer@agriconnect.demo",
    "password": "Demo@123"
  }
  ```
- **Response**: `200 OK` with `access_token` (Bearer JWT) and user profile.

### `POST /api/auth/otp/request`
Generates a mock OTP for demonstration and SMS verification.
- **Response**: `{"success": true, "otp_demo": "123456", "is_mock": true}`

### `POST /api/auth/otp/verify`
Validates entered OTP.

### `GET /api/auth/me` & `PUT /api/auth/me`
Retrieves or updates current user profile, language preference, or UPI settlement address.

---

## 2. Crop Listings (`/api/listings`)

### `GET /api/listings`
Retrieve crop listings with optional query filters:
- `crop_name`: Filter by crop name (e.g. `Tomato`)
- `category`: Filter by category (e.g. `Vegetables`, `Cereals`)
- `location`: Filter by district or state
- `status_filter`: `OPEN`, `CLOSED`, or `ALL`
- `min_price`, `max_price`: Numerical price filters

### `POST /api/listings` *(Requires Role: FARMER)*
Publish a new harvest listing for live auction.
- **Reward**: Awards +20 loyalty points exactly once per published listing.
- **Fields**: `crop_name`, `category`, `quantity`, `unit`, `quality`, `expected_price`, `minimum_price`, `harvest_date`, `description`, `location`, `image_url`.

### `GET /api/listings/{id}`
Returns detailed produce information, farmer details, current highest bid, and total bids count.

---

## 3. Real-Time Bidding & Auctions (`/api/bids`)

### `POST /api/bids` *(Requires Role: BUYER)*
Place a competitive bid on an active listing.
- **Validation Rules**:
  - Listing must be in `OPEN` status.
  - Buyer cannot bid on own listing.
  - Bid amount must be >= farmer's `minimum_price`.
  - Bid amount must strictly exceed current highest bid.
- **Broadcast**: Dispatches `new_bid` event to Socket.IO room `listing_{id}`.

### `POST /api/bids/{id}/accept` *(Requires Role: FARMER)*
Farmer accepts a winning bid.
- **Execution**:
  - Closes listing (status `CLOSED`).
  - Rejects competing bids (status `REJECTED`).
  - Creates atomic `Transaction` record with digitally signed receipt number.
  - Credits farmer +100 loyalty points (awarded exactly once).
  - Broadcasts `bid_accepted` and `listing_closed` over Socket.IO.

---

## 4. Buyer Prepaid Wallet (`/api/wallet`)

### `GET /api/wallet`
Returns wallet balance, currency, and recent ledger entries.

### `POST /api/wallet/deposit`
Simulates sandbox top-up (UPI/NEFT) tagged as `[DEMO PAYMENT]` with idempotency protection.

---

## 5. Market Intelligence & Mandi Pricing (`/api/market-prices`)

### `GET /api/market-prices`
Returns Agmarknet & data.gov.in daily market records with modal, minimum, and maximum prices.

### `POST /api/market-prices/recommend`
Computes the true net farmer revenue after transportation and handling deductions:
$$\text{Estimated Net Amount} = (\text{Reported Price} \times \text{Quantity}) - \text{Estimated Transport Cost} - \text{Other Handling Costs}$$

---

## 6. Agri AI Assistant (`/api/ai`)

### `POST /api/ai/chat`
Context-aware agricultural assistant. Gathers farmer's listings, bids, rewards ledger, and regional Mandi prices to answer queries without hallucinations in English, Kannada, or Hindi.

### `GET /api/ai/languages`
Lists the 22 constitutionally scheduled Indian languages with native scripts, voice codes, and operational status.

---

## 7. Socket.IO Real-Time Events

| Event Name | Direction | Payload | Description |
|---|---|---|---|
| `join_listing` | Client -> Server | `{"listing_id": 1}` | Joins room `listing_{id}` |
| `leave_listing` | Client -> Server | `{"listing_id": 1}` | Leaves room `listing_{id}` |
| `join_user_room` | Client -> Server | `{"user_id": 1}` | Joins room `user_{id}` |
| `new_bid` | Server -> Client (Room) | Full bid object | Real-time bid broadcast |
| `bid_accepted` | Server -> Client (Room) | Transaction object | Auction settlement broadcast |
| `listing_closed`| Server -> Client (Room) | `{"listing_id": 1}` | Auction room closure |
| `notification` | Server -> Client (User) | Notification object | Direct user notification |
