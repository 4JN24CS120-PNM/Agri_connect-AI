"""Clean project-wide generated dummy records and mock accounts across ALL tables.

Preserves genuine user accounts (IDs 1, 2, 3, 4, 5, 6, 7, 8, 41, 42, 117, 220, 221),
their genuine listings, bids, profiles, equipment, storage facility (#1 green vault),
farmer group (#11 raitha-bandhu), equipment orders, payments, chats, and transactions.
"""

import sqlite3

DB_PATH = 'd:/AgriConnect-AI/backend/agriconnect.db'

GENUINE_USER_IDS = (1, 2, 3, 4, 5, 6, 7, 8, 41, 42, 117, 220, 221)


def clean():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = OFF")
    genuine_in = f"({','.join(map(str, GENUINE_USER_IDS))})"

    # 1. Identify synthetic/test users to remove
    cursor.execute(f"SELECT id FROM users WHERE id NOT IN {genuine_in}")
    test_user_ids = [row[0] for row in cursor.fetchall()]
    print(f"Identified {len(test_user_ids)} test/mock users to remove.")

    # Clean records referencing non-genuine users across ALL modules
    user_ref_tables = [
        ("bids", "buyer_id"),
        ("crop_listings", "farmer_id"),
        ("transactions", "farmer_id"),
        ("transactions", "buyer_id"),
        ("equipment_orders", "user_id"),
        ("equipment_orders", "owner_id"),
        ("equipment_products", "owner_id"),
        ("equipment_maintenance_logs", "owner_id"),
        ("payments", "payer_user_id"),
        ("payments", "seller_user_id"),
        ("cashfree_vendors", "user_id"),
        ("user_verifications", "user_id"),
        ("verification_documents", "user_id"),
        ("verification_audit_logs", "user_id"),
        ("notifications", "user_id"),
        ("farmer_profiles", "user_id"),
        ("buyer_profiles", "user_id"),
        ("transport_profiles", "user_id"),
        ("storage_profiles", "user_id"),
        ("admin_profiles", "user_id"),
        ("equipment_owner_profiles", "user_id"),
        ("support_tickets", "user_id"),
        ("storage_facilities", "provider_id"),
        ("storage_bookings", "farmer_id"),
        ("transport_requests", "requester_id"),
        ("transport_offers", "provider_id"),
        ("farmer_groups", "leader_id"),
        ("group_members", "farmer_id"),
        ("group_contributions", "farmer_id"),
        ("admin_audit_logs", "admin_id"),
        ("admin_invites", "invited_by_id"),
        ("rewards_ledger", "farmer_id"),
        ("ai_chat_sessions", "user_id"),
        ("profile_drafts", "user_id"),
    ]

    for tbl, col in user_ref_tables:
        try:
            cursor.execute(f"DELETE FROM {tbl} WHERE {col} IS NOT NULL AND {col} NOT IN {genuine_in}")
            if cursor.rowcount:
                print(f"Cleaned {cursor.rowcount} rows from {tbl}.{col}")
        except Exception as e:
            print(f"Note on {tbl}.{col}: {e}")

    # Clean ai_usage_records for non-genuine or anonymous test calls
    try:
        cursor.execute(f"DELETE FROM ai_usage_records WHERE user_id IS NULL OR user_id NOT IN {genuine_in}")
        if cursor.rowcount:
            print(f"Cleaned {cursor.rowcount} test rows from ai_usage_records")
    except Exception as e:
        print(f"Note on ai_usage_records: {e}")

    # Clean NULL owner/demo profile drafts
    cursor.execute(f"DELETE FROM profile_drafts WHERE user_id IS NULL")

    # Delete synthetic/test users
    if test_user_ids:
        in_clause = f"({','.join(map(str, test_user_ids))})"
        cursor.execute(f"DELETE FROM users WHERE id IN {in_clause}")
        print(f"Deleted {len(test_user_ids)} test users.")

    # Complete Buyer Wallet Removal: wipe legacy demo ₹50,000 wallet accounts & demo wallet txns
    cursor.execute("DELETE FROM wallet_transactions")
    if cursor.rowcount:
        print(f"Cleaned {cursor.rowcount} legacy demo wallet_transactions")
    cursor.execute("DELETE FROM wallet_accounts")
    if cursor.rowcount:
        print(f"Cleaned {cursor.rowcount} legacy demo wallet_accounts")

    # Mark market prices as official benchmark data
    cursor.execute("UPDATE market_prices SET is_demo_data = 0 WHERE is_demo_data = 1")

    # Clean orphaned secondary records referencing deleted listings/txns/sessions/groups/etc.
    orphan_cleanups = [
        "DELETE FROM bids WHERE listing_id NOT IN (SELECT id FROM crop_listings)",
        "DELETE FROM handover_protections WHERE transaction_id NOT IN (SELECT id FROM transactions)",
        "DELETE FROM group_members WHERE group_id NOT IN (SELECT id FROM farmer_groups)",
        "DELETE FROM group_contributions WHERE group_id NOT IN (SELECT id FROM farmer_groups)",
        "DELETE FROM transport_offers WHERE request_id NOT IN (SELECT id FROM transport_requests)",
        "DELETE FROM storage_bookings WHERE facility_id NOT IN (SELECT id FROM storage_facilities)",
        "DELETE FROM ai_chat_messages WHERE session_id NOT IN (SELECT id FROM ai_chat_sessions)",
        "DELETE FROM payment_refunds WHERE payment_id NOT IN (SELECT id FROM payments)",
        "DELETE FROM payment_webhook_events WHERE cashfree_order_id NOT IN (SELECT cashfree_order_id FROM payments WHERE cashfree_order_id IS NOT NULL)",
    ]
    for sql in orphan_cleanups:
        try:
            cursor.execute(sql)
            if cursor.rowcount:
                print(f"Cleaned {cursor.rowcount} orphaned rows: {sql.split('FROM ')[1].split(' WHERE')[0]}")
        except Exception as e:
            print(f"Note on orphan cleanup ({sql}): {e}")

    conn.commit()

    # Verify remaining genuine counts
    cursor.execute("SELECT COUNT(*) FROM users")
    print(f"Remaining genuine users: {cursor.fetchone()[0]}")
    for r in cursor.execute("SELECT id, name, role FROM users ORDER BY id").fetchall():
        print(f"  User #{r[0]}: {r[1]} ({r[2]})")

    cursor.execute("SELECT COUNT(*) FROM crop_listings")
    print(f"Remaining genuine crop listings: {cursor.fetchone()[0]}")
    for r in cursor.execute("SELECT id, crop_name, quantity, expected_price, farmer_id FROM crop_listings").fetchall():
        print(f"  Listing #{r[0]}: {r[1]} - {r[2]} quintals (₹{r[3]}) by Farmer #{r[4]}")

    cursor.execute("SELECT COUNT(*) FROM equipment_products")
    print(f"Remaining genuine equipment products: {cursor.fetchone()[0]}")
    for r in cursor.execute("SELECT id, name, price, stock_quantity, owner_id FROM equipment_products").fetchall():
        print(f"  Equipment #{r[0]}: {r[1]} (₹{r[2]}) by Owner #{r[4]}")

    cursor.execute("SELECT COUNT(*) FROM storage_facilities")
    print(f"Remaining genuine storage facilities: {cursor.fetchone()[0]}")
    cursor.execute("SELECT COUNT(*) FROM farmer_groups")
    print(f"Remaining genuine farmer groups: {cursor.fetchone()[0]}")

    conn.close()


if __name__ == '__main__':
    clean()
