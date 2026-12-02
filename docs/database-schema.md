# AgriConnect AI — Complete 5-Role & 38-Problem Database Schema

The database is built with SQLAlchemy ORM, compatible with PostgreSQL and SQLite, incorporating strict foreign keys, indexing on queried fields, decimal-safe financial types, and UTC timestamps.

---

## Entity Relationship Overview

```mermaid
erDiagram
    USERS ||--o| FARMER_PROFILES : has
    USERS ||--o| BUYER_PROFILES : has
    USERS ||--o| TRANSPORT_PROFILES : has
    USERS ||--o| STORAGE_PROFILES : has
    USERS ||--o| WALLET_ACCOUNTS : owns
    USERS ||--o{ CROP_LISTINGS : publishes
    USERS ||--o{ BIDS : places
    USERS ||--o{ TRANSACTIONS : participates
    USERS ||--o{ REWARDS_LEDGER : earns
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ SUPPORT_TICKETS : files
    USERS ||--o{ CERTIFICATION_RECORDS : holds

    CROP_LISTINGS ||--o{ BIDS : receives
    CROP_LISTINGS ||--o{ TRANSACTIONS : results_in
    CROP_LISTINGS ||--o| CROP_LOTS : passport

    TRANSACTIONS ||--o| HANDOVER_PROTECTIONS : secured_by

    CROP_LOTS ||--o{ TRACEABILITY_EVENTS : logs

    FARMER_GROUPS ||--o{ GROUP_MEMBERS : includes
    FARMER_GROUPS ||--o{ GROUP_CONTRIBUTIONS : pools

    TRANSPORT_REQUESTS ||--o{ TRANSPORT_OFFERS : receives
    TRANSPORT_REQUESTS ||--o| DELIVERY_TRACKINGS : monitors

    STORAGE_FACILITIES ||--o{ STORAGE_BOOKINGS : reserves

    WALLET_ACCOUNTS ||--o{ WALLET_TRANSACTIONS : records
    EQUIPMENT_PRODUCTS ||--o{ EQUIPMENT_ORDERS : fulfills
```

---

## 1. User & Identity Tables

### `users`
- `id`: Integer (Primary Key, Autoincrement)
- `name`: String(100), Not Null
- `email`: String(120), Unique, Indexed, Nullable
- `mobile`: String(20), Unique, Indexed, Not Null
- `password_hash`: String(255), Not Null
- `role`: String(20) (`FARMER`, `BUYER`, `TRANSPORT`, `STORAGE`, `ADMIN`), Not Null
- `preferred_language`: String(10), Default `'en'` (Supports 22 Eighth Schedule languages)
- `location`: String(150), Default `'Karnataka, India'`
- `is_verified`: Boolean, Default `False`
- `is_active`: Boolean, Default `True`
- `created_at`: DateTime(timezone=True), UTC
- `updated_at`: DateTime(timezone=True), UTC

### `transport_profiles`
- `id`: Integer (PK)
- `user_id`: Integer, FK (`users.id`, ON DELETE CASCADE), Unique
- `company_name`: String(150)
- `vehicle_type`: String(100) (Mini Truck, Heavy Truck, Refrigerated Van, Tractor)
- `vehicle_number`: String(50)
- `driving_license`: String(50)
- `max_capacity_tonnes`: Float
- `base_rate_per_km`: Float
- `service_areas`: String(255)
- `is_verified`: Boolean
- `rating`: Float

### `storage_profiles`
- `id`: Integer (PK)
- `user_id`: Integer, FK (`users.id`, ON DELETE CASCADE), Unique
- `company_name`: String(150)
- `facility_name`: String(150)
- `warehouse_type`: String(100) (Cold Storage, Dry Grain Warehouse, Ventilated Shed)
- `address`: String(255)
- `district`: String(100)
- `state`: String(100)
- `total_capacity_tonnes`: Float
- `available_capacity_tonnes`: Float
- `monthly_rate_per_quintal`: Float
- `has_cctv`: Boolean
- `is_fssai_certified`: Boolean
- `is_verified`: Boolean

---

## 2. Produce & Bidding Engine

### `crop_listings`
- `id`: Integer (PK)
- `farmer_id`: Integer, FK (`users.id`, ON DELETE CASCADE), Indexed
- `crop_name`: String(100), Indexed
- `category`: String(50)
- `quantity`: Float
- `unit`: String(20) (`quintal`, `tonne`, `kg`)
- `quality`: String(50) (`Grade A`, `Grade B`, `Grade C`, `Organic`)
- `expected_price`: Float
- `minimum_price`: Float (Floor price)
- `harvest_date`: String(50)
- `description`: Text
- `location`: String(150)
- `status`: String(20) (`OPEN`, `CLOSED`, `EXPIRED`, `CANCELLED`)
- `image_url`: String(255)

### `bids`
- `id`: Integer (PK)
- `listing_id`: Integer, FK (`crop_listings.id`, ON DELETE CASCADE), Indexed
- `buyer_id`: Integer, FK (`users.id`, ON DELETE CASCADE), Indexed
- `bid_amount`: Float (Price per unit in INR)
- `requested_quantity`: Float
- `total_bid_amount`: Float
- `status`: String(20) (`ACTIVE`, `ACCEPTED`, `REJECTED`, `WITHDRAWN`)
- `created_at`: DateTime(timezone=True), UTC

### `transactions`
- `id`: Integer (PK)
- `listing_id`: Integer, FK (`crop_listings.id`)
- `accepted_bid_id`: Integer, FK (`bids.id`), Unique
- `farmer_id`: Integer, FK (`users.id`)
- `buyer_id`: Integer, FK (`users.id`)
- `quantity`: Float
- `agreed_price`: Float
- `total_amount`: Float
- `payment_status`: String(30) (`Pending Payment`, `Escrow Secured`, `Paid`, `Refunded`)
- `transaction_status`: String(30) (`Confirmed`, `Completed`, `Cancelled - Buyer No Show`)
- `receipt_number`: String(50), Unique, Indexed

---

## 3. 38-Problem Solution Tables

### `handover_protections` (Module 13 & 1)
- `id`: Integer (PK)
- `transaction_id`: Integer, FK (`transactions.id`), Unique
- `pickup_time`: String(50)
- `grace_period_hours`: Integer (Default 24)
- `deadline_time`: String(50)
- `otp_code`: String(10) (6-digit physical collection token)
- `qr_token`: String(100)
- `status`: String(30) (`PENDING_PICKUP`, `VERIFIED_COMPLETED`, `NO_SHOW_REPORTED`, `COMPENSATED`)
- `no_show_reported_at`: DateTime
- `no_show_reason`: Text
- `penalty_deposit_amount`: Float (5% commitment penalty)
- `backup_buyer_notified`: Boolean

### `crop_lots` & `traceability_events` (Module 14 & 22)
- `crop_lots`: `id`, `lot_code`, `listing_id`, `farmer_id`, `crop_name`, `variety`, `harvest_date`, `farm_location`, `farming_method`, `soil_type`, `irrigation_source`, `qr_code_token`, `quality_score`.
- `traceability_events`: `id`, `lot_id`, `event_stage`, `description`, `location`, `recorded_by`, `timestamp`.

### `farmer_groups`, `group_members`, `group_contributions` (Module 15)
- `farmer_groups`: `id`, `leader_id`, `name`, `registration_number`, `district`, `state`, `bank_account_or_upi`, `total_members`, `description`.
- `group_members`: `id`, `group_id`, `farmer_id`, `role`, `farm_size_acres`, `joined_at`.
- `group_contributions`: `id`, `group_id`, `farmer_id`, `crop_name`, `quantity`, `unit`, `agreed_base_price`, `payout_status`, `settled_amount`, `settlement_date`.

### `transport_requests`, `transport_offers`, `delivery_trackings` (Module 7 & 24)
- `transport_requests`: `id`, `requester_id`, `transaction_id`, `crop_name`, `quantity`, `unit`, `pickup_location`, `delivery_location`, `distance_km`, `max_budget`, `status`.
- `transport_offers`: `id`, `request_id`, `provider_id`, `quote_amount`, `vehicle_type`, `driver_name`, `driver_phone`, `status`.
- `delivery_trackings`: `id`, `request_id`, `current_stage`, `current_location`, `driver_contact`, `damage_reported`, `damage_description`, `damage_photo_url`.

### `storage_facilities` & `storage_bookings` (Module 4 & 18)
- `storage_facilities`: `id`, `provider_id`, `name`, `facility_type`, `location`, `district`, `state`, `total_capacity_tonnes`, `available_capacity_tonnes`, `daily_rate_per_quintal`, `cold_storage_temp_celsius`, `contact_number`.
- `storage_bookings`: `id`, `facility_id`, `farmer_id`, `crop_name`, `quantity_quintals`, `start_date`, `duration_days`, `total_estimated_cost`, `status`.

### `support_tickets` (Module 38)
- `id`: Integer (PK)
- `user_id`: Integer, FK (`users.id`)
- `transaction_id`: Integer, FK (`transactions.id`), Nullable
- `ticket_number`: String(50), Unique
- `category`: String(50) (`PAYMENT_DELAY`, `CROP_DAMAGE`, `BUYER_NO_SHOW`, `QUALITY_DISPUTE`, `WEIGHMENT_DISCREPANCY`, `PLATFORM_ASSISTANCE`)
- `subject`: String(200)
- `description`: Text
- `priority`: String(20) (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`)
- `status`: String(30) (`OPEN`, `IN_REVIEW`, `RESOLVED`, `CLOSED`)
- `admin_resolution`: Text
