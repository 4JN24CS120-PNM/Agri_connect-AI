"""
Utility script to remove all mock/demo and existing user/role/marketplace data
from the AgriConnect AI database, leaving the platform ready for genuine new registrations.
"""
import os
import shutil
from sqlalchemy import text
from app.core.config import settings
from app.db.database import SessionLocal
from app.models.models import (
    AIChatMessage,
    AIChatSession,
    AIUsageRecord,
    AdminAuditLog,
    AdminInvite,
    AdminProfile,
    AdministratorRequest,
    Bid,
    BuyerProfile,
    CashfreeVendor,
    CertificationRecord,
    CropImage,
    CropListing,
    CropLot,
    DeliveryTracking,
    EquipmentMaintenanceLog,
    EquipmentOrder,
    EquipmentOwnerProfile,
    EquipmentProduct,
    FarmerGroup,
    FarmerProfile,
    GroupContribution,
    GroupMember,
    HandoverProtection,
    Invoice,
    InvoiceAuditLog,
    InvoiceItem,
    MarketIntelligencePreference,
    MarketPrice,
    Notification,
    PaymentRecord,
    PaymentRefund,
    PaymentWebhookEvent,
    ProfileDraft,
    RewardsLedger,
    StorageBooking,
    StorageFacility,
    StorageProfile,
    SupportTicket,
    TraceabilityEvent,
    Transaction,
    TransportOffer,
    TransportProfile,
    TransportRequest,
    User,
    UserVerification,
    VerificationAuditLog,
    VerificationDocument,
    WalletAccount,
    WalletTransaction,
)


def _clear_directory_contents(directory: str) -> None:
    if not directory or not os.path.isdir(directory):
        return
    for entry in os.listdir(directory):
        if entry == ".gitkeep":
            continue
        full_path = os.path.join(directory, entry)
        if os.path.isdir(full_path):
            _clear_directory_contents(full_path)
        elif os.path.isfile(full_path):
            os.remove(full_path)


def clean_database(only_demo=False, clear_files=True):
    db = SessionLocal()
    try:
        print("Cleaning data from AgriConnect AI...")

        # If only_demo is True, delete users with .demo domain and their cascades
        if only_demo:
            demo_users = db.query(User).filter(User.email.like("%@agriconnect.demo")).all()
            demo_user_ids = [u.id for u in demo_users]

            db.query(DeliveryTracking).filter(DeliveryTracking.driver_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(TransportOffer).filter(TransportOffer.transporter_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(TransportRequest).filter(TransportRequest.farmer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(SupportTicket).filter(SupportTicket.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(HandoverProtection).filter(HandoverProtection.farmer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(Transaction).filter(
                (Transaction.buyer_id.in_(demo_user_ids)) | (Transaction.farmer_id.in_(demo_user_ids))
            ).delete(synchronize_session=False)
            db.query(TraceabilityEvent).delete(synchronize_session=False)
            db.query(WalletTransaction).delete(synchronize_session=False)
            db.query(StorageBooking).filter(
                (StorageBooking.farmer_id.in_(demo_user_ids)) | (StorageBooking.facility_id.in_(demo_user_ids))
            ).delete(synchronize_session=False)
            db.query(GroupContribution).filter(GroupContribution.farmer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(GroupMember).filter(GroupMember.farmer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(CropLot).filter(CropLot.farmer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(CropImage).delete(synchronize_session=False)
            db.query(Bid).filter(Bid.buyer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(AIChatMessage).delete(synchronize_session=False)
            db.query(AIChatSession).filter(AIChatSession.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(WalletAccount).filter(WalletAccount.buyer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(TransportProfile).filter(TransportProfile.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(StorageFacility).filter(StorageFacility.provider_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(StorageProfile).filter(StorageProfile.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(RewardsLedger).filter(RewardsLedger.farmer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(Notification).filter(Notification.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(FarmerProfile).filter(FarmerProfile.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(FarmerGroup).filter(FarmerGroup.leader_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(CropListing).filter(CropListing.farmer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(CertificationRecord).filter(CertificationRecord.farmer_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(BuyerProfile).filter(BuyerProfile.user_id.in_(demo_user_ids)).delete(synchronize_session=False)
            db.query(AdminAuditLog).filter(AdminAuditLog.admin_id.in_(demo_user_ids)).delete(synchronize_session=False)

            for u in demo_users:
                db.delete(u)

            # Remove ONLY confirmed demo equipment rows (preserving genuine owner-created listings)
            demo_equip_ids = [
                e.id
                for e in db.query(EquipmentProduct)
                .filter(
                    (EquipmentProduct.is_demo_data == True)  # noqa: E712
                    | (
                        EquipmentProduct.owner_id.is_(None)
                        & EquipmentProduct.sponsored_label.like("Demo Partner Offer%")
                    )
                )
                .all()
            ]
            if demo_equip_ids:
                db.query(EquipmentOrder).filter(EquipmentOrder.product_id.in_(demo_equip_ids)).delete(synchronize_session=False)
                db.query(EquipmentMaintenanceLog).filter(EquipmentMaintenanceLog.equipment_id.in_(demo_equip_ids)).delete(synchronize_session=False)
                db.query(EquipmentProduct).filter(EquipmentProduct.id.in_(demo_equip_ids)).delete(synchronize_session=False)
        else:
            # Complete clean slate: remove all user, role, warehouse, logistics, marketplace, payment, and dummy records
            # Preserve only live online public market observations, source statuses, and mandi geocode cache.
            models_to_clear = [
                InvoiceAuditLog,
                InvoiceItem,
                Invoice,
                PaymentRefund,
                PaymentWebhookEvent,
                PaymentRecord,
                CashfreeVendor,
                VerificationAuditLog,
                VerificationDocument,
                UserVerification,
                DeliveryTracking,
                TransportOffer,
                TransportRequest,
                StorageBooking,
                StorageFacility,
                SupportTicket,
                HandoverProtection,
                TraceabilityEvent,
                CropLot,
                CropImage,
                Transaction,
                Bid,
                CropListing,
                GroupContribution,
                GroupMember,
                FarmerGroup,
                EquipmentMaintenanceLog,
                EquipmentOrder,
                EquipmentProduct,
                EquipmentOwnerProfile,
                WalletTransaction,
                WalletAccount,
                RewardsLedger,
                Notification,
                AIChatMessage,
                AIChatSession,
                AIUsageRecord,
                ProfileDraft,
                MarketIntelligencePreference,
                MarketPrice,
                CertificationRecord,
                AdminAuditLog,
                AdminInvite,
                AdministratorRequest,
                AdminProfile,
                TransportProfile,
                StorageProfile,
                BuyerProfile,
                FarmerProfile,
                User,
            ]
            for model in models_to_clear:
                db.query(model).delete(synchronize_session=False)

            cleared_tables = [m.__tablename__ for m in models_to_clear]
            try:
                placeholders = ", ".join(f"'{t}'" for t in cleared_tables)
                db.execute(text(f"DELETE FROM sqlite_sequence WHERE name IN ({placeholders})"))
            except Exception:
                pass

            if clear_files:
                _clear_directory_contents(settings.UPLOAD_DIR)
                _clear_directory_contents(settings.PRIVATE_STORAGE_DIR)

        db.commit()
        print("All user, role, warehouse, logistics, and dummy data successfully removed.")
    except Exception as e:
        db.rollback()
        print(f"Error cleaning demo data: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    clean_database(only_demo=False)
