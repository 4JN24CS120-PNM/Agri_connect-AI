import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import socketio

from app.core.config import settings
from app.db.database import engine, Base
from app.sockets.sio import sio

# Import route modules
from app.api.routes import (
    auth, farmers, buyers, listings, bids,
    transactions, wallet, rewards, equipment,
    orders, market_prices, ai, notifications, admin,
    protection, traceability, farmer_groups,
    transport, storage, support, certifications, export, role_orders,
    market_price_routes, cashfree_routes, verification_routes, invoice_routes,
    analytics
)

def ensure_columns_exist():
    from sqlalchemy import inspect, text
    inspector = inspect(engine)

    table_column_additions = {
        "users": [
            ("is_super_admin", "BOOLEAN DEFAULT FALSE"),
            ("verification_status", "VARCHAR(30) DEFAULT 'NOT_SUBMITTED'"),
        ],
        "admin_profiles": [
            ("organization", "VARCHAR(150)"),
        ],
        "farmer_profiles": [
            ("village", "VARCHAR(100)"),
            ("taluk", "VARCHAR(100)"),
            ("district", "VARCHAR(100)"),
            ("state", "VARCHAR(100)"),
            ("farm_name", "VARCHAR(150)"),
            ("land_unit", "VARCHAR(50) DEFAULT 'acres'"),
            ("irrigation_type", "VARCHAR(100)"),
            ("farming_method", "VARCHAR(100)"),
            ("crop_varieties", "VARCHAR(255)"),
            ("farming_experience_years", "INTEGER"),
            ("soil_type", "VARCHAR(100)"),
            ("farming_season", "VARCHAR(100)"),
            ("harvest_availability", "VARCHAR(150)"),
            ("cultivation_notes", "TEXT"),
            ("verification_status", "VARCHAR(30) DEFAULT 'NOT_SUBMITTED'"),
        ],
        "buyer_profiles": [
            ("representative_name", "VARCHAR(100)"),
            ("business_location", "VARCHAR(150)"),
            ("business_address", "VARCHAR(255)"),
            ("district", "VARCHAR(100)"),
            ("state", "VARCHAR(100)"),
            ("preferred_crops", "VARCHAR(255)"),
            ("crop_varieties", "VARCHAR(255)"),
            ("required_quantities", "VARCHAR(150)"),
            ("measurement_unit", "VARCHAR(50) DEFAULT 'quintal'"),
            ("purchasing_capacity", "VARCHAR(150)"),
            ("buying_frequency", "VARCHAR(100)"),
            ("transport_preferences", "VARCHAR(150)"),
            ("payment_preferences", "VARCHAR(150)"),
            ("delivery_locations", "VARCHAR(255)"),
        ],
        "crop_listings": [
            ("remaining_quantity", "FLOAT"),
            ("allow_partial_sales", "BOOLEAN DEFAULT FALSE"),
            ("bidding_end_at", "TIMESTAMP"),
            ("auto_close_at", "TIMESTAMP"),
        ],
        "bids": [
            ("pickup_date", "VARCHAR(50)"),
            ("transport_arrangement", "VARCHAR(100) DEFAULT 'Buyer Arranged'"),
            ("valid_until", "TIMESTAMP"),
            ("rejection_reason", "VARCHAR(255)"),
            ("updated_at", "TIMESTAMP"),
        ],
        "transactions": [
            ("order_number", "VARCHAR(50)"),
            ("unit", "VARCHAR(20) DEFAULT 'quintal'"),
            ("is_partial_sale", "BOOLEAN DEFAULT FALSE"),
            ("payment_method", "VARCHAR(80) DEFAULT 'Wallet Sandbox (DEMO)'"),
            ("is_demo_payment", "BOOLEAN DEFAULT TRUE"),
            ("order_source", "VARCHAR(30) DEFAULT 'AUCTION'"),
            ("shipping_address", "VARCHAR(255)"),
            ("order_confirmation_status", "VARCHAR(40) DEFAULT 'PENDING_BUYER_CONFIRMATION'"),
            ("confirmation_deadline", "TIMESTAMP"),
            ("buyer_confirmed_at", "TIMESTAMP"),
            ("pickup_scheduled_at", "VARCHAR(100)"),
            ("pickup_location", "VARCHAR(255)"),
            ("transport_arrangement", "VARCHAR(100)"),
            ("pickup_change_request", "TEXT"),
            ("delivery_status", "VARCHAR(40) DEFAULT 'PENDING_PICKUP'"),
            ("delivery_confirmed_at", "TIMESTAMP"),
            ("cancelled_at", "TIMESTAMP"),
            ("cancellation_reason", "TEXT"),
            ("payment_type", "VARCHAR(40) DEFAULT 'CROP_AUCTION_PURCHASE'"),
            ("delivery_charge", "FLOAT DEFAULT 0.0"),
            ("platform_charge", "FLOAT DEFAULT 0.0"),
            ("payable_amount", "FLOAT"),
            ("cashfree_order_id", "VARCHAR(120)"),
            ("cashfree_payment_id", "VARCHAR(120)"),
            ("settlement_status", "VARCHAR(40) DEFAULT 'NOT_APPLICABLE'"),
            ("seller_share_amount", "FLOAT"),
            ("platform_commission_amount", "FLOAT"),
        ],
        "ai_chat_sessions": [
            ("role_context", "VARCHAR(30) DEFAULT 'FARMER'"),
            ("language", "VARCHAR(10) DEFAULT 'en'"),
            ("model_name", "VARCHAR(100) DEFAULT 'qwen2.5:3b'"),
        ],
        "ai_chat_messages": [
            ("model_name", "VARCHAR(100)"),
            ("provider", "VARCHAR(30) DEFAULT 'ollama'"),
            ("status", "VARCHAR(30) DEFAULT 'COMPLETED'"),
            ("error_message", "TEXT"),
            ("tool_calls_json", "TEXT"),
            ("prompt_tokens", "INTEGER DEFAULT 0"),
            ("output_tokens", "INTEGER DEFAULT 0"),
            ("total_tokens", "INTEGER DEFAULT 0"),
        ],
        "transport_profiles": [
            ("contact_person", "VARCHAR(100)"),
            ("transport_types", "VARCHAR(255)"),
            ("capacity_unit", "VARCHAR(30) DEFAULT 'tonnes'"),
            ("pricing_model", "VARCHAR(100)"),
            ("operating_routes", "VARCHAR(255)"),
            ("crop_categories_handled", "VARCHAR(255)"),
            ("working_hours", "VARCHAR(100)"),
            ("availability_schedule", "VARCHAR(150)"),
            ("district", "VARCHAR(100)"),
            ("state", "VARCHAR(100)"),
            ("verification_status", "VARCHAR(20) DEFAULT 'PENDING'"),
        ],
        "storage_profiles": [
            ("contact_person", "VARCHAR(100)"),
            ("capacity_unit", "VARCHAR(30) DEFAULT 'tonnes'"),
            ("pricing_model", "VARCHAR(100)"),
            ("crop_categories_supported", "VARCHAR(255)"),
            ("storage_conditions", "VARCHAR(255)"),
            ("temperature_management", "VARCHAR(150)"),
            ("cold_storage_capable", "BOOLEAN DEFAULT FALSE"),
            ("working_hours", "VARCHAR(100)"),
            ("booking_availability", "VARCHAR(150)"),
            ("loading_unloading_facilities", "BOOLEAN DEFAULT TRUE"),
            ("transport_accessibility", "VARCHAR(150)"),
            ("inspection_status", "VARCHAR(30) DEFAULT 'PENDING'"),
            ("verification_status", "VARCHAR(20) DEFAULT 'PENDING'"),
        ],
        "equipment_products": [
            ("owner_id", "INTEGER"),
            ("brand", "VARCHAR(100)"),
            ("model_name", "VARCHAR(100)"),
            ("manufacturing_year", "INTEGER"),
            ("condition", "VARCHAR(50) DEFAULT 'Good'"),
            ("specifications_json", "TEXT"),
            ("photos_json", "TEXT"),
            ("listing_mode", "VARCHAR(20) DEFAULT 'BOTH'"),
            ("hourly_rate", "FLOAT"),
            ("daily_rate", "FLOAT"),
            ("weekly_rate", "FLOAT"),
            ("selling_price", "FLOAT"),
            ("delivery_charge", "FLOAT DEFAULT 0.0"),
            ("available_from", "VARCHAR(30)"),
            ("available_to", "VARCHAR(30)"),
            ("availability_status", "VARCHAR(30) DEFAULT 'AVAILABLE'"),
            ("blocked_dates_json", "TEXT"),
            ("location", "VARCHAR(150)"),
            ("service_areas", "VARCHAR(255)"),
            ("is_demo_data", "BOOLEAN DEFAULT FALSE"),
            ("updated_at", "TIMESTAMP"),
        ],
        "equipment_orders": [
            ("owner_id", "INTEGER"),
            ("order_type", "VARCHAR(20) DEFAULT 'PURCHASE'"),
            ("start_date", "VARCHAR(30)"),
            ("end_date", "VARCHAR(30)"),
            ("duration_unit", "VARCHAR(20)"),
            ("duration_count", "INTEGER DEFAULT 1"),
            ("delivery_charge", "FLOAT DEFAULT 0.0"),
            ("booking_status", "VARCHAR(30) DEFAULT 'REQUESTED'"),
            ("payment_status", "VARCHAR(60) DEFAULT 'UNPAID (Payment on Handover)'"),
            ("is_demo_payment", "BOOLEAN DEFAULT FALSE"),
            ("buyer_notes", "TEXT"),
            ("owner_notes", "TEXT"),
            ("rejection_reason", "VARCHAR(255)"),
            ("handover_notes", "TEXT"),
            ("return_condition", "VARCHAR(100)"),
            ("return_notes", "TEXT"),
            ("approved_at", "TIMESTAMP"),
            ("confirmed_at", "TIMESTAMP"),
            ("handover_at", "TIMESTAMP"),
            ("returned_at", "TIMESTAMP"),
            ("completed_at", "TIMESTAMP"),
            ("updated_at", "TIMESTAMP"),
            ("payment_type", "VARCHAR(40) DEFAULT 'EQUIPMENT_PURCHASE'"),
            ("platform_charge", "FLOAT DEFAULT 0.0"),
            ("payable_amount", "FLOAT"),
            ("cashfree_order_id", "VARCHAR(120)"),
            ("cashfree_payment_id", "VARCHAR(120)"),
            ("settlement_status", "VARCHAR(40) DEFAULT 'NOT_APPLICABLE'"),
            ("seller_share_amount", "FLOAT"),
            ("platform_commission_amount", "FLOAT"),
        ],
        "market_prices": [
            ("variety", "VARCHAR(100)"),
            ("grade", "VARCHAR(50)"),
            ("currency", "VARCHAR(10) DEFAULT 'INR'"),
            ("source_url", "VARCHAR(500)"),
            ("source_type", "VARCHAR(50) DEFAULT 'legacy_db'"),
            ("retrieved_at", "TIMESTAMP"),
            ("record_hash", "VARCHAR(64)"),
        ],
    }

    with engine.connect() as conn:
        for table_name, cols_spec in table_column_additions.items():
            if not inspector.has_table(table_name):
                continue
            existing_cols = {c['name'] for c in inspector.get_columns(table_name)}
            for col_name, col_type in cols_spec:
                if col_name not in existing_cols:
                    try:
                        conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}"))
                        conn.commit()
                    except Exception as e:
                        print(f"Column add note ({table_name}.{col_name}): {e}")

        # Backfill remaining_quantity on existing open/closed crop_listings if NULL
        try:
            conn.execute(text(
                "UPDATE crop_listings SET remaining_quantity = quantity WHERE remaining_quantity IS NULL"
            ))
            conn.execute(text(
                "UPDATE crop_listings SET allow_partial_sales = FALSE WHERE allow_partial_sales IS NULL"
            ))
            conn.execute(text(
                "UPDATE transactions SET order_number = 'ORD-' || receipt_number WHERE order_number IS NULL AND receipt_number IS NOT NULL"
            ))
            conn.execute(text(
                "UPDATE equipment_products SET listing_mode = 'SALE' WHERE listing_mode IS NULL"
            ))
            conn.execute(text(
                "UPDATE equipment_products SET availability_status = 'AVAILABLE' WHERE availability_status IS NULL"
            ))
            conn.execute(text(
                "UPDATE equipment_products SET is_demo_data = TRUE WHERE owner_id IS NULL AND sponsored_label LIKE 'Demo Partner Offer%'"
            ))
            conn.execute(text(
                "UPDATE equipment_orders SET order_type = 'PURCHASE' WHERE order_type IS NULL"
            ))
            conn.execute(text(
                "UPDATE equipment_orders SET booking_status = 'CONFIRMED' WHERE booking_status IS NULL AND order_status = 'Placed'"
            ))
            conn.commit()
        except Exception as e:
            print(f"Backfill note: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure tables are initialized
    print("Initializing AgriConnect AI database tables for real-time user data...")
    Base.metadata.create_all(bind=engine)
    ensure_columns_exist()
    yield
    # Shutdown

fastapi_app = FastAPI(
    title="AgriConnect AI API",
    description="Intelligent Farmer-to-Market Direct Trading and Bidding Platform Backend",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware
fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all for development & local dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Uploads directory
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
fastapi_app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Health check
@fastapi_app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AgriConnect AI API & Real-Time Bidding Engine",
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT
    }

# Register API routers
fastapi_app.include_router(auth.router, prefix="/api")
fastapi_app.include_router(farmers.router, prefix="/api")
fastapi_app.include_router(buyers.router, prefix="/api")
fastapi_app.include_router(listings.router, prefix="/api")
fastapi_app.include_router(bids.router, prefix="/api")
fastapi_app.include_router(transactions.router, prefix="/api")
fastapi_app.include_router(wallet.router, prefix="/api")
fastapi_app.include_router(rewards.router, prefix="/api")
fastapi_app.include_router(equipment.router, prefix="/api")
fastapi_app.include_router(orders.router, prefix="/api")
fastapi_app.include_router(market_prices.router, prefix="/api")
fastapi_app.include_router(market_price_routes.router, prefix="/api")
fastapi_app.include_router(cashfree_routes.router, prefix="/api")
fastapi_app.include_router(verification_routes.router, prefix="/api")
fastapi_app.include_router(invoice_routes.router, prefix="/api")
fastapi_app.include_router(ai.router, prefix="/api")
fastapi_app.include_router(ai.profile_builder_router, prefix="/api")
fastapi_app.include_router(notifications.router, prefix="/api")
fastapi_app.include_router(admin.router, prefix="/api")
fastapi_app.include_router(protection.router, prefix="/api")
fastapi_app.include_router(traceability.router, prefix="/api")
fastapi_app.include_router(farmer_groups.router, prefix="/api")
fastapi_app.include_router(transport.router, prefix="/api")
fastapi_app.include_router(storage.router, prefix="/api")
fastapi_app.include_router(support.router, prefix="/api")
fastapi_app.include_router(certifications.router, prefix="/api")
fastapi_app.include_router(export.router, prefix="/api")
fastapi_app.include_router(role_orders.router, prefix="/api")
fastapi_app.include_router(analytics.router, prefix="/api")

# Wrap FastAPI with Socket.IO ASGI application
app = socketio.ASGIApp(
    socketio_server=sio,
    other_asgi_app=fastapi_app,
    socketio_path="socket.io"
)
