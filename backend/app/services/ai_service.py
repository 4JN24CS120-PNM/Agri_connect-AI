import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import (
    AIChatMessage,
    AIChatSession,
    Bid,
    CropListing,
    MarketPrice,
    ProfileDraft,
    RewardsLedger,
    User,
)
from app.services.ollama_service import (
    ollama_generate_json,
    run_ollama_chat,
)
from app.services.speech_service import SpeechService


# ---------------------------------------------------------------------------
# Unified Role Schema Registry (All 5 Roles - Security Hardened)
# ---------------------------------------------------------------------------
ROLE_ORDERED_FIELDS: Dict[str, List[Tuple[str, Dict[str, str], bool]]] = {
    "FARMER": [
        ("name", {"en": "What is your full name?", "kn": "ನಿಮ್ಮ ಪೂರ್ಣ ಹೆಸರೇನು?", "hi": "आपका पूरा नाम क्या है?"}, True),
        ("village", {"en": "Which village or town are you from?", "kn": "ನಿಮ್ಮ ಗ್ರಾಮ ಅಥವಾ ಊರಿನ ಹೆಸರೇನು?", "hi": "आपका गांव या कस्बा कौन सा है?"}, True),
        ("district", {"en": "Which district and state is your farm located in?", "kn": "ನಿಮ್ಮ ಕೃಷಿ ಜಮೀನು ಯಾವ ಜಿಲ್ಲೆ ಮತ್ತು ರಾಜ್ಯದಲ್ಲಿದೆ?", "hi": "आपका खेत किस जिले और राज्य में स्थित है?"}, True),
        ("farm_name", {"en": "What is the name of your farm or land holding?", "kn": "ನಿಮ್ಮ ಕೃಷಿ ಜಮೀನು ಅಥವಾ ತೋಟದ ಹೆಸರೇನು?", "hi": "आपके खेत या फार्म का क्या नाम है?"}, True),
        ("farm_size_acres", {"en": "How much land area do you cultivate (e.g., 5 acres or 2 hectares)?", "kn": "ನೀವು ಎಷ್ಟು ಎಕರೆ ಅಥವಾ ಗುಂಟೆ ಜಮೀನಿನಲ್ಲಿ ಕೃಷಿ ಮಾಡುತ್ತೀರಿ?", "hi": "आप कितने एकड़ या हेक्टेयर में खेती करते हैं?"}, True),
        ("irrigation_type", {"en": "What type of irrigation do you use, such as borewell, drip, sprinkler, canal, or rainfed?", "kn": "ನಿಮ್ಮ ಜಮೀನಿಗೆ ಯಾವ ರೀತಿಯ ನೀರಾವರಿ ಇದೆ? ಕೊಳವೆಬಾವಿ, ಹನಿ ನೀರಾವರಿ, ಅಥವಾ ಮಳೆಯಾಶ್ರಿತ?", "hi": "सिंचाई के लिए आप क्या उपयोग करते हैं - बोरवेल, ड्रिप, स्प्रिंकलर, नहर, या वर्षा आधारित?"}, True),
        ("farming_method", {"en": "What farming method do you practice (for example Organic, Natural/ZBNF, or Conventional)?", "kn": "ನೀವು ಯಾವ ಕೃಷಿ ಪದ್ಧತಿಯನ್ನು ಅನುಸರಿಸುತ್ತೀರಿ (ಸಾವಯವ, ನೈಸರ್ಗಿಕ, ಅಥವಾ ಸಾಂಪ್ರದಾಯಿಕ)?", "hi": "आप किस प्रकार की खेती करते हैं (जैविक, प्राकृतिक, या पारंपरिक)?"}, True),
        ("primary_crops", {"en": "Which main crops do you grow?", "kn": "ನೀವು ಯಾವ ಪ್ರಮುಖ ಬೆಳೆಗಳನ್ನು ಬೆಳೆಯುತ್ತೀರಿ?", "hi": "आप मुख्य रूप से कौन सी फसलें उगाते हैं?"}, True),
        ("crop_varieties", {"en": "Which specific varieties of these crops do you grow?", "kn": "ಈ ಬೆಳೆಗಳ ಯಾವ ತಳಿಗಳನ್ನು ನೀವು ಬೆಳೆಯುತ್ತೀರಿ?", "hi": "आप इन फसलों की कौन सी किस्में उगाते हैं?"}, True),
        ("farming_experience_years", {"en": "How many years of farming experience do you have?", "kn": "ನಿಮಗೆ ಎಷ್ಟು ವರ್ಷಗಳ ಕೃಷಿ ಅನುಭವವಿದೆ?", "hi": "आपको खेती का कितने वर्षों का अनुभव है?"}, True),
        ("preferred_language", {"en": "Which language do you prefer for assistance?", "kn": "ಸಹಾಯಕ್ಕಾಗಿ ನೀವು ಯಾವ ಭಾಷೆಯನ್ನು ಇಷ್ಟಪಡುತ್ತೀರಿ?", "hi": "आप किस भाषा में सहायता पसंद करते हैं?"}, True),
    ],
    "BUYER": [
        ("business_name", {"en": "What is the name of your business or organization?", "kn": "ನಿಮ್ಮ ವ್ಯಾಪಾರ ಅಥವಾ ಸಂಸ್ಥೆಯ ಹೆಸರೇನು?", "hi": "आपके व्यवसाय या कंपनी का नाम क्या है?"}, True),
        ("representative_name", {"en": "Who is the representative or contact person handling purchases?", "kn": "ಖರೀದಿಯನ್ನು ನಿರ್ವಹಿಸುವ ಪ್ರತಿನಿಧಿ ಅಥವಾ ಸಂಪರ್ಕ ವ್ಯಕ್ತಿಯ ಹೆಸರೇನು?", "hi": "खरीद संभालने वाले प्रतिनिधि या संपर्क व्यक्ति का नाम क्या है?"}, True),
        ("business_type", {"en": "What type of buyer are you (Wholesaler, Retailer, Food Processor, or Exporter)?", "kn": "ನಿಮ್ಮ ವ್ಯಾಪಾರದ ಪ್ರಕಾರ ಯಾವುದು (ಸಗಟು ವ್ಯಾಪಾರಿ, ಚಿಲ್ಲರೆ, ಸಂಸ್ಕರಣೆ, ಅಥವಾ ರಫ್ತುದಾರ)?", "hi": "आप किस प्रकार के खरीदार हैं (थोक व्यापारी, खुदरा विक्रेता, प्रोसेसर, या निर्यातक)?"}, True),
        ("business_location", {"en": "Where is your business located (city, district, state)?", "kn": "ನಿಮ್ಮ ವ್ಯಾಪಾರ ಎಲ್ಲಿ ಸ್ಥಾಪಿತವಾಗಿದೆ (ನಗರ, ಜಿಲ್ಲೆ, ರಾಜ್ಯ)?", "hi": "आपका व्यवसाय कहाँ स्थित है (शहर, जिला, राज्य)?"}, True),
        ("preferred_crops", {"en": "Which crops are you looking to buy?", "kn": "ನೀವು ಯಾವ ಬೆಳೆಗಳನ್ನು ಖರೀದಿಸಲು ಬಯಸುತ್ತೀರಿ?", "hi": "आप कौन सी फसलें खरीदना चाहते हैं?"}, True),
        ("required_quantities", {"en": "What quantities do you typically purchase per order?", "kn": "ನೀವು ಪ್ರತಿ ಬಾರಿ ಎಷ್ಟು ಪ್ರಮಾಣದಲ್ಲಿ ಬೆಳೆ ಖರೀದಿಸುತ್ತೀರಿ?", "hi": "आप आमतौर पर प्रति ऑर्डर कितनी मात्रा में खरीदारी करते हैं?"}, True),
        ("purchasing_capacity", {"en": "What is your monthly or seasonal purchasing capacity?", "kn": "ನಿಮ್ಮ ಮಾಸಿಕ ಅಥವಾ ಋತುಮಾನದ ಖರೀದಿ ಸಾಮರ್ಥ್ಯ ಎಷ್ಟು?", "hi": "आपकी मासिक या मौसमी खरीद क्षमता क्या है?"}, True),
        ("delivery_locations", {"en": "Which delivery hubs or cities can you accept produce in?", "kn": "ನೀವು ಯಾವ ಸ್ಥಳಗಳಲ್ಲಿ ಸರಕು ವಿತರಣೆಯನ್ನು ಸ್ವೀಕರಿಸುತ್ತೀರಿ?", "hi": "आप किन स्थानों या शहरों में डिलीवरी ले सकते हैं?"}, True),
        ("preferred_language", {"en": "Which language do you prefer for assistance?", "kn": "ಸಹಾಯಕ್ಕಾಗಿ ನೀವು ಯಾವ ಭಾಷೆಯನ್ನು ಇಷ್ಟಪಡುತ್ತೀರಿ?", "hi": "आप किस भाषा में सहायता पसंद करते हैं?"}, True),
    ],
    "TRANSPORT": [
        ("company_name", {"en": "What is your transport company or fleet name?", "kn": "ನಿಮ್ಮ ಸಾರಿಗೆ ಕಂಪನಿ ಅಥವಾ ವಾಹನ ಸೇವೆಯ ಹೆಸರೇನು?", "hi": "आपकी ट्रांसपोर्ट कंपनी या बेड़े का नाम क्या है?"}, True),
        ("contact_person", {"en": "Who is the primary contact person or operator?", "kn": "ಮುಖ್ಯ ಸಂಪರ್ಕ ವ್ಯಕ್ತಿ ಅಥವಾ ಚಾಲಕರ ಹೆಸರೇನು?", "hi": "मुख्य संपर्क व्यक्ति या ऑपरेटर का नाम क्या है?"}, True),
        ("vehicle_type", {"en": "What vehicle types do you operate (e.g., Mini Truck, Heavy Truck, Refrigerated Van)?", "kn": "ನೀವು ಯಾವ ರೀತಿಯ ವಾಹನಗಳನ್ನು ಹೊಂದಿದ್ದೀರಿ (ಮಿನಿ ಟ್ರಕ್, ಭಾರಿ ಟ್ರಕ್, ಕೋಲ್ಡ್ ವ್ಯಾನ್)?", "hi": "आप किस प्रकार के वाहन चलाते हैं (मिनी ट्रक, भारी ट्रक, रेफ्रिजरेटेड वैन)?"}, True),
        ("vehicle_number", {"en": "What is your primary vehicle registration number?", "kn": "ನಿಮ್ಮ ಮುಖ್ಯ ವಾಹನದ ನೋಂದಣಿ ಸಂಖ್ಯೆ ಏನು?", "hi": "आपके मुख्य वाहन का पंजीकरण नंबर क्या है?"}, True),
        ("max_capacity_tonnes", {"en": "What is the load capacity in tonnes (e.g., 5 tonnes)?", "kn": "ವಾಹನದ ಗರಿಷ್ಠ ಲೋಡ್ ಸಾಮರ್ಥ್ಯ ಎಷ್ಟು ಟನ್‌ಗಳು?", "hi": "वाहन की अधिकतम लोड क्षमता कितने टन है?"}, True),
        ("operating_routes", {"en": "Which operating routes or districts do you serve?", "kn": "ನೀವು ಯಾವ ಮಾರ್ಗಗಳು ಅಥವಾ ಜಿಲ್ಲೆಗಳಲ್ಲಿ ಸೇವೆ ಸಲ್ಲಿಸುತ್ತೀರಿ?", "hi": "आप किन मार्गों या जिलों में सेवा प्रदान करते हैं?"}, True),
        ("crop_categories_handled", {"en": "Which crop categories can you transport safely?", "kn": "ನೀವು ಯಾವ ಬೆಳೆ ವರ್ಗಗಳನ್ನು ಸುರಕ್ಷಿತವಾಗಿ ಸಾಗಿಸುತ್ತೀರಿ?", "hi": "आप किस प्रकार की फसलें सुरक्षित रूप से ले जा सकते हैं?"}, True),
        ("base_rate_per_km", {"en": "What is your base pricing rate per km (in INR)?", "kn": "ಪ್ರತಿ ಕಿಲೋಮೀಟರ್‌ಗೆ ನಿಮ್ಮ ಮೂಲ ಸಾರಿಗೆ ದರ ಎಷ್ಟು?", "hi": "प्रति किलोमीटर आपका आधार किराया (₹) क्या है?"}, True),
        ("availability_schedule", {"en": "What are your working hours and availability schedule?", "kn": "ನಿಮ್ಮ ಕೆಲಸದ ಸಮಯ ಮತ್ತು ಲಭ್ಯತೆಯ ವೇಳಾಪಟ್ಟಿ ಏನು?", "hi": "आपके काम के घंटे और उपलब्धता का समय क्या है?"}, True),
        ("preferred_language", {"en": "Which language do you prefer?", "kn": "ನೀವು ಯಾವ ಭಾಷೆಯನ್ನು ಇಷ್ಟಪಡುತ್ತೀರಿ?", "hi": "आप किस भाषा को प्राथमिकता देते हैं?"}, True),
    ],
    "STORAGE": [
        ("company_name", {"en": "What is your warehouse business or organization name?", "kn": "ನಿಮ್ಮ ಗೋದಾಮು ಸಂಸ್ಥೆಯ ಹೆಸರೇನು?", "hi": "आपके गोदाम या कोल्ड स्टोरेज व्यवसाय का नाम क्या है?"}, True),
        ("facility_name", {"en": "What is the name of your storage facility or cold storage unit?", "kn": "ನಿಮ್ಮ ಶೇಖರಣಾ ಘಟಕ ಅಥವಾ ಕೋಲ್ಡ್ ಸ್ಟೋರೇಜ್ ಹೆಸರೇನು?", "hi": "आपकी भंडारण सुविधा या कोल्ड स्टोरेज यूनिट का नाम क्या है?"}, True),
        ("warehouse_type", {"en": "What facility type is it (Cold Storage, Dry Grain Warehouse, Silo, or Ventilated Shed)?", "kn": "ಇದು ಯಾವ ರೀತಿಯ ಶೇಖರಣಾ ಘಟಕ (ಕೋಲ್ಡ್ ಸ್ಟೋರೇಜ್, ಒಣ ಧಾನ್ಯ ಗೋದಾಮು)?", "hi": "यह किस प्रकार की सुविधा है (कोल्ड स्टोरेज, ड्राई वेयरहाउस, साइलो)?"}, True),
        ("address", {"en": "Where is your storage facility located (address, district, and state)?", "kn": "ನಿಮ್ಮ ಗೋದಾಮು ಎಲ್ಲಿ ಸ್ಥಾಪಿತವಾಗಿದೆ (ವಿಳಾಸ, ಜಿಲ್ಲೆ, ರಾಜ್ಯ)?", "hi": "आपकी भंडारण सुविधा कहाँ स्थित है (पता, जिला, राज्य)?"}, True),
        ("total_capacity_tonnes", {"en": "What is the total and currently available storage capacity in tonnes?", "kn": "ಒಟ್ಟು ಮತ್ತು ಪ್ರಸ್ತುತ ಲಭ್ಯವಿರುವ ಶೇಖರಣಾ ಸಾಮರ್ಥ್ಯ ಎಷ್ಟು ಟನ್‌ಗಳು?", "hi": "कुल और वर्तमान में उपलब्ध भंडारण क्षमता कितने टन है?"}, True),
        ("crop_categories_supported", {"en": "Which crop categories can your facility store?", "kn": "ನಿಮ್ಮ ಘಟಕದಲ್ಲಿ ಯಾವ ಬೆಳೆ ವರ್ಗಗಳನ್ನು ಶೇಖರಿಸಬಹುದು?", "hi": "आपकी सुविधा में किन फसलों का भंडारण किया जा सकता है?"}, True),
        ("temperature_management", {"en": "What temperature management or storage conditions do you offer?", "kn": "ನೀವು ಯಾವ ತಾಪಮಾನ ನಿಯಂತ್ರಣ ಅಥವಾ ಶೇಖರಣಾ ಸೌಲಭ್ಯಗಳನ್ನು ನೀಡುತ್ತೀರಿ?", "hi": "आप किस प्रकार का तापमान नियंत्रण या भंडारण वातावरण प्रदान करते हैं?"}, True),
        ("monthly_rate_per_quintal", {"en": "What is your pricing rate per quintal per month (in INR)?", "kn": "ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್‌ಗೆ ತಿಂಗಳ ಶೇಖರಣಾ ದರ (₹) ಎಷ್ಟು?", "hi": "प्रति क्विंटल मासिक भंडारण दर (₹) क्या है?"}, True),
        ("working_hours", {"en": "What are your operating hours and loading/unloading accessibility?", "kn": "ಕೆಲಸದ ಸಮಯ ಮತ್ತು ಲೋಡಿಂಗ್/ಅನ್‌ಲೋಡಿಂಗ್ ಸೌಲಭ್ಯ ಹೇಗಿದೆ?", "hi": "कामकाज के घंटे और लोडिंग/अनलोडिंग सुविधा क्या है?"}, True),
        ("preferred_language", {"en": "Which language do you prefer?", "kn": "ನೀವು ಯಾವ ಭಾಷೆಯನ್ನು ಇಷ್ಟಪಡುತ್ತೀರಿ?", "hi": "आप किस भाषा को प्राथमिकता देते हैं?"}, True),
    ],
    "EQUIPMENT_OWNER": [
        ("name", {"en": "What is your full name?", "kn": "ನಿಮ್ಮ ಪೂರ್ಣ ಹೆಸರೇನು?", "hi": "आपका पूरा नाम क्या है?"}, True),
        ("business_name", {"en": "What is your equipment store or hiring center name?", "kn": "ನಿಮ್ಮ ಕೃಷಿ ಉಪಕರಣ ಕೇಂದ್ರದ ಹೆಸರೇನು?", "hi": "आपके कृषि उपकरण केंद्र या व्यवसाय का नाम क्या है?"}, True),
        ("owner_type", {"en": "Are you an Individual Owner, Custom Hiring Center, Cooperative, or Dealer?", "kn": "ನೀವು ವೈಯಕ್ತಿಕ ಮಾಲೀಕರೇ, ಬಾಡಿಗೆ ಕೇಂದ್ರವೇ, ಸಹಕಾರಿ ಸಂಘವೇ, ಅಥವಾ ಡೀಲರ್ ಆಗಿದ್ದೀರಾ?", "hi": "क्या आप व्यक्तिगत मालिक, कस्टम हायरिंग सेंटर, सहकारी समिति या डीलर हैं?"}, True),
        ("address", {"en": "What is your equipment yard address, district, and state?", "kn": "ನಿಮ್ಮ ಉಪಕರಣ ಕೇಂದ್ರದ ವಿಳಾಸ, ಜಿಲ್ಲೆ ಮತ್ತು ರಾಜ್ಯ ಯಾವುದು?", "hi": "आपके उपकरण केंद्र का पता, जिला और राज्य क्या है?"}, True),
        ("service_areas", {"en": "Which villages or districts do you deliver equipment to?", "kn": "ನೀವು ಯಾವ ಗ್ರಾಮಗಳು ಅಥವಾ ಜಿಲ್ಲೆಗಳಿಗೆ ಸೇವೆ ನೀಡುತ್ತೀರಿ?", "hi": "आप किन गांवों या जिलों में सेवा देते हैं?"}, True),
        ("working_hours", {"en": "What are your working hours for equipment pickup and delivery?", "kn": "ಉಪಕರಣ ವಿತರಣೆಗೆ ನಿಮ್ಮ ಕೆಲಸದ ಸಮಯ ಯಾವುದು?", "hi": "उपकरण पिकअप और डिलीवरी के लिए आपके कामकाज का समय क्या है?"}, False),
        ("preferred_language", {"en": "Which language do you prefer?", "kn": "ನೀವು ಯಾವ ಭಾಷೆಯನ್ನು ಇಷ್ಟಪಡುತ್ತೀರಿ?", "hi": "आप किस भाषा को प्राथमिकता देते हैं?"}, True),
    ],
    "ADMIN": [
        ("name", {"en": "What is your administrator display name?", "kn": "ನಿಮ್ಮ ನಿರ್ವಾಹಕ ಹೆಸರೇನು?", "hi": "आपका व्यवस्थापक नाम क्या है?"}, True),
        ("department", {"en": "Which platform department do you oversee?", "kn": "ನೀವು ಯಾವ ವಿಭಾಗವನ್ನು ನಿರ್ವಹಿಸುತ್ತೀರಿ?", "hi": "आप किस विभाग की देखरेख करते हैं?"}, True),
        ("designation", {"en": "What is your official designation or title?", "kn": "ನಿಮ್ಮ ಅಧಿಕೃತ ಹುದ್ದೆ ಯಾವುದು?", "hi": "आपका आधिकारिक पद क्या है?"}, True),
        ("managed_region", {"en": "Which region or jurisdiction are you assigned to?", "kn": "ನಿಮಗೆ ಯಾವ ಪ್ರದೇಶವನ್ನು ನಿಯೋಜಿಸಲಾಗಿದೆ?", "hi": "आपको कौन सा क्षेत्र या अधिकार क्षेत्र सौंपा गया है?"}, True),
        ("responsibilities", {"en": "Briefly describe your administrative responsibilities.", "kn": "ನಿಮ್ಮ ನಿರ್ವಹಣಾ ಜವಾಬ್ದಾರಿಗಳನ್ನು ಸಂಕ್ಷಿಪ್ತವಾಗಿ ತಿಳಿಸಿ.", "hi": "अपनी प्रशासनिक जिम्मेदारियों का संक्षिप्त विवरण दें।"}, True),
        ("preferred_language", {"en": "Which language do you prefer?", "kn": "ನೀವು ಯಾವ ಭಾಷೆಯನ್ನು ಇಷ್ಟಪಡುತ್ತೀರಿ?", "hi": "आप किस भाषा को प्राथमिकता देते हैं?"}, True),
    ],
}

ALLOWED_FIELDS_BY_ROLE: Dict[str, set] = {
    "FARMER": {
        "name", "location", "preferred_language", "farm_size_acres", "land_unit",
        "primary_crops", "crop_varieties", "farm_name", "village", "district", "state",
        "irrigation_type", "farming_method", "farming_experience_years", "soil_type",
        "farming_season", "harvest_availability", "cultivation_notes", "upi_id",
    },
    "BUYER": {
        "name", "location", "preferred_language", "business_name", "representative_name",
        "gst_number", "business_type", "business_location", "business_address", "district",
        "state", "preferred_crops", "crop_varieties", "required_quantities", "measurement_unit",
        "purchasing_capacity", "buying_frequency", "transport_preferences",
        "payment_preferences", "delivery_locations",
    },
    "TRANSPORT": {
        "name", "location", "preferred_language", "company_name", "contact_person",
        "vehicle_type", "transport_types", "vehicle_number", "driving_license",
        "max_capacity_tonnes", "capacity_unit", "base_rate_per_km", "pricing_model",
        "service_areas", "operating_routes", "crop_categories_handled",
        "working_hours", "availability_schedule", "district", "state",
    },
    "STORAGE": {
        "name", "location", "preferred_language", "company_name", "contact_person",
        "facility_name", "warehouse_type", "address", "district", "state",
        "total_capacity_tonnes", "available_capacity_tonnes", "capacity_unit",
        "monthly_rate_per_quintal", "pricing_model", "crop_categories_supported",
        "storage_conditions", "temperature_management", "cold_storage_capable",
        "working_hours", "booking_availability", "loading_unloading_facilities",
        "transport_accessibility",
    },
    "EQUIPMENT_OWNER": {
        "name", "location", "preferred_language", "business_name", "owner_name",
        "owner_type", "gst_or_reg_number", "address", "district", "state",
        "service_areas", "working_hours", "contact_notes",
    },
    "ADMIN": {
        "name", "location", "preferred_language", "department", "designation",
        "responsibilities", "managed_region", "contact_notes",
    },
}

LIST_FIELDS = {
    "primary_crops", "preferred_crops", "crop_categories_handled",
    "crop_categories_supported", "operating_routes", "service_areas",
    "delivery_locations", "crop_varieties",
}


class AIService:
    ALLOWED_FARMER_FIELDS = ALLOWED_FIELDS_BY_ROLE["FARMER"]
    ALLOWED_BUYER_FIELDS = ALLOWED_FIELDS_BY_ROLE["BUYER"]
    ALLOWED_FIELDS_BY_ROLE = ALLOWED_FIELDS_BY_ROLE

    @staticmethod
    def get_role_schema(role: str) -> Dict[str, Any]:
        norm = (role or "FARMER").upper()
        if norm not in ROLE_ORDERED_FIELDS:
            norm = "FARMER"
        return {
            "role": norm,
            "allowed_fields": sorted(ALLOWED_FIELDS_BY_ROLE[norm]),
            "ordered_fields": [
                {"field": f, "question": q, "required": req}
                for f, q, req in ROLE_ORDERED_FIELDS[norm]
            ],
        }

    @staticmethod
    def get_user_context(db: Session, user: Optional[User]) -> Dict[str, Any]:
        context = {
            "user_role": user.role if user else "GUEST",
            "user_name": user.name if user else "Visitor",
            "location": user.location if user else "Karnataka, India",
            "listings": [],
            "bids_received": [],
            "reward_points": 0,
            "market_samples": [],
        }

        if user and user.role.upper() == "FARMER":
            listings = db.query(CropListing).filter(CropListing.farmer_id == user.id).all()
            context["listings"] = [
                {
                    "id": l.id,
                    "crop": l.crop_name,
                    "quantity": f"{l.quantity} {l.unit}",
                    "remaining_quantity": f"{l.remaining_quantity if l.remaining_quantity is not None else l.quantity} {l.unit}",
                    "expected_price": f"₹{l.expected_price}",
                    "status": l.status,
                    "bids_count": len(l.bids),
                }
                for l in listings
            ]
            bids = (
                db.query(Bid)
                .join(CropListing)
                .filter(CropListing.farmer_id == user.id)
                .order_by(Bid.bid_amount.desc())
                .limit(5)
                .all()
            )
            context["bids_received"] = [
                {
                    "crop": b.listing.crop_name,
                    "buyer_id": b.buyer_id,
                    "bid_amount": f"₹{b.bid_amount}/{b.listing.unit}",
                    "status": b.status,
                }
                for b in bids
            ]
            pts = db.query(RewardsLedger.points).filter(RewardsLedger.farmer_id == user.id).all()
            context["reward_points"] = sum(p[0] for p in pts)

        market_records = db.query(MarketPrice).order_by(MarketPrice.imported_at.desc()).limit(8).all()
        context["market_samples"] = [
            {
                "crop": m.crop_name,
                "market": m.market_name,
                "district": m.district,
                "state": m.state,
                "modal_price": m.modal_price,
                "unit": m.unit,
                "reporting_date": m.reporting_date,
                "source": m.source,
                "is_demo_data": bool(m.is_demo_data),
            }
            for m in market_records
        ]
        return context

    @staticmethod
    async def process_chat(
        db: Session,
        user: Optional[User],
        query: str,
        session_id: Optional[int] = None,
        language: str = "en",
        confirm_action: bool = False,
        confirmed_tool_call: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Delegate conversational AI chat directly to keyless local Ollama service."""
        return await run_ollama_chat(
            db=db,
            user=user,
            query=query,
            session_id=session_id,
            language=language,
            confirm_action=confirm_action,
            confirmed_tool_call=confirmed_tool_call,
        )

    # -----------------------------------------------------------------------
    # Multilingual Deterministic & Local Ollama Extraction Utilities
    # -----------------------------------------------------------------------
    @staticmethod
    def _detect_script_language(text: str, preferred_language: str = "en") -> str:
        if any("\u0c80" <= ch <= "\u0cff" for ch in text):
            return "kn"
        if any("\u0900" <= ch <= "\u097f" for ch in text):
            return "hi"
        if any("\u0b80" <= ch <= "\u0bff" for ch in text):
            return "ta"
        if any("\u0c00" <= ch <= "\u0c7f" for ch in text):
            return "te"
        if any("\u0d00" <= ch <= "\u0d7f" for ch in text):
            return "ml"
        if any("\u0a80" <= ch <= "\u0aff" for ch in text):
            return "gu"
        if any("\u0980" <= ch <= "\u09ff" for ch in text):
            return "bn"
        if any("\u0a00" <= ch <= "\u0a7f" for ch in text):
            return "pa"
        return SpeechService.normalize_language_code(preferred_language or "en")

    @staticmethod
    def _extract_number(text: str) -> Optional[float]:
        word_nums = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "half": 0.5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "fifteen": 15, "twenty": 20, "twenty five": 25, "thirty": 30, "forty": 40, "fifty": 50,
            "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಹತ್ತು": 10,
            "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "दस": 10, "बीस": 20,
        }
        m = re.search(r"(-?\d+(?:\.\d+)?)", text)
        if m:
            try:
                return float(m.group(1))
            except ValueError:
                pass
        low = text.lower()
        for word, val in word_nums.items():
            if re.search(rf"(?<![\w-]){re.escape(word)}\b", low) or word in text:
                if f"negative {word}" in low or f"minus {word}" in low:
                    return -float(val)
                return float(val)
        return None

    @staticmethod
    def _clean_prefix(val: str) -> str:
        v = (val or "").strip()
        patterns = [
            r"^(my name is|name is|i am|this is|call me)\s+",
            r"^(ನನ್ನ ಹೆಸರು|ಹೆಸರು|ನಾನು)\s+",
            r"^(मेरा नाम|नाम है|मैं)\s+",
            r"^(i am from|i live in|we are from|my village is|village is|located in|located at|from)\s+",
            r"^(ನನ್ನ ಊರು|ನಮ್ಮ ಊರು|ಗ್ರಾಮ|ಊರು)\s+",
            r"^(मेरा गांव|गांव है|गांव|शहर|मेरा स्थान)\s+",
            r"^(farm name is|my farm is called|farm is called|my farm name is)\s+",
            r"^(we grow|i grow|i cultivate|crops are|primary crop is|crops grown are)\s+",
            r"^(business name is|my business name is|company name is|firm name is|our company is)\s+",
            r"^(representative name is|representative is|contact person is)\s+",
            r"^(varieties are|crop varieties are|variety is)\s+",
            r"^(facility name is|warehouse name is)\s+",
        ]
        for _ in range(2):
            for pat in patterns:
                v = re.sub(pat, "", v, flags=re.IGNORECASE).strip()
        return re.sub(r"[\.\,\!\?]+$", "", v).strip()

    @staticmethod
    def _normalize_irrigation(text: str) -> Optional[str]:
        low = text.lower()
        if "drip" in low or "ಹನಿ" in text or "ड्रिप" in text:
            return "Drip"
        if "sprinkler" in low or "ತುಂತುರು" in text:
            return "Sprinkler"
        if "borewell" in low or "bore well" in low or "tube well" in low or "ಕೊಳವೆಬಾವಿ" in text or "बोरवेल" in text:
            return "Borewell"
        if "canal" in low or "ನಾಲಾ" in text or "नहर" in text:
            return "Canal"
        if "rainfed" in low or "rain" in low or "dryland" in low or "ಮಳೆಯಾಶ್ರಿತ" in text or "वर्षा" in text:
            return "Rainfed"
        return None

    @staticmethod
    def _normalize_farming_method(text: str) -> Optional[str]:
        low = text.lower()
        if "organic" in low or "ಸಾವಯವ" in text or "जैविक" in text or "natural" in low or "ನೈಸರ್ಗಿಕ" in text or "प्राकृतिक" in text:
            return "Natural / Organic"
        if "zero budget" in low or "zbnf" in low:
            return "Zero Budget"
        if "hydroponic" in low or "precision" in low:
            return "Hydroponic"
        if "conventional" in low or "chemical" in low or "ಸಾಂಪ್ರದಾಯಿಕ" in text or "पारंपरिक" in text:
            return "Conventional"
        return None

    @staticmethod
    def _normalize_business_type(text: str) -> Optional[str]:
        low = text.lower()
        if "wholesal" in low or "ಸಗಟು" in text or "थोक" in text:
            return "Wholesaler"
        if "retail" in low or "supermarket" in low or "ಚಿಲ್ಲರೆ" in text or "खुदरा" in text:
            return "Retailer"
        if "process" in low or "ಸಂಸ್ಕರಣೆ" in text or "प्रसंस्करण" in text:
            return "Food Processor"
        if "export" in low or "ರಫ್ತು" in text or "निर्यात" in text:
            return "Exporter"
        return None

    @staticmethod
    def _normalize_language(text: str) -> Optional[str]:
        low = text.lower().strip()
        for lang in SpeechService.get_supported_languages():
            code = lang["code"].lower()
            name = lang["name"].lower()
            native = lang["native"]
            if name in low or native in text or re.search(rf"\b{re.escape(code)}\b", low):
                return lang["code"]
        return None

    @staticmethod
    def _parse_location_text(loc_text: str, profile: Dict[str, Any], target_field: str) -> None:
        cleaned = AIService._clean_prefix(loc_text)
        loc_mod = re.sub(r"\b(village|town|district|taluk|state)\b", "", cleaned, flags=re.IGNORECASE)
        loc_mod = re.sub(r"\s+\bin\b\s+", ",", loc_mod, flags=re.IGNORECASE)
        parts = [p.strip(" ,.") for p in loc_mod.split(",") if p.strip(" ,.")]
        if len(parts) >= 3:
            profile["village"] = parts[0]
            profile["district"] = parts[1]
            profile["state"] = parts[2]
            profile["location"] = f"{parts[1]}, {parts[2]}"
        elif len(parts) == 2:
            if target_field == "village":
                profile["village"] = parts[0]
                profile["district"] = parts[1]
            elif target_field == "district":
                profile["district"] = parts[0]
                profile["state"] = parts[1]
            else:
                profile[target_field] = parts[0]
                profile["state"] = parts[1]
            profile["location"] = f"{parts[0]}, {parts[1]}"
        elif len(parts) == 1 and parts[0]:
            profile[target_field] = parts[0]
            if target_field in ("district", "state") and not profile.get("location"):
                profile["location"] = parts[0]

    @staticmethod
    def _detect_profile_intent(text: str) -> Optional[str]:
        low = text.lower()
        if any(w in low for w in ["fill", "missing", "complete", "pending", "ಬಾಕಿ", "ಭರ್ತಿ", "बाकी", "भरें"]):
            return "fill_missing"
        if any(w in low for w in ["update", "edit", "change", "modify", "ನವೀಕರಿಸಿ", "ಬದಲಾಯಿಸಿ", "अपडेट", "बदलें"]):
            return "update"
        return None

    @staticmethod
    def _build_spoken_summary(profile: Dict[str, Any], role: str, lang_key: str) -> str:
        items = [f"{k.replace('_', ' ')}: {v}" for k, v in profile.items() if v is not None and v != ""]
        if not items:
            return "No profile details have been captured yet."
        summary_body = "; ".join(items)
        if lang_key == "kn":
            return f"ನಿಮ್ಮ {role} ಪ್ರೊಫೈಲ್ ಸಾರಾಂಶ: {summary_body}. ದಯವಿಟ್ಟು ಸರಿ ಇದೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸಿ."
        if lang_key == "hi":
            return f"आपकी {role} प्रोफ़ाइल का सारांश: {summary_body}। कृपया जांचें और पुष्टि करें।"
        return f"Here is your {role} profile summary: {summary_body}. Please verify before saving."

    @staticmethod
    async def process_profile_builder(req, caller_user: Optional[User] = None, db: Optional[Session] = None) -> Dict[str, Any]:
        """
        Unified Multi-Role Conversational & Voice Profile Builder (All 5 Roles).
        Supports local Ollama structured extraction (when running) + deterministic multilingual extraction,
        natural voice commands (read back, repeat, go back, skip, add/remove item, change field),
        schema validation, anti-fabrication, and strict Administrator security controls.
        """
        role = (getattr(req, "role", None) or "FARMER").upper()
        if role not in ROLE_ORDERED_FIELDS:
            role = "FARMER"

        # STRICT ADMIN SECURITY CHECK (Module 4D): never permit public/uninvited ADMIN self-onboarding
        if role == "ADMIN":
            authorized_admin = bool(caller_user and caller_user.role == "ADMIN")
            if not authorized_admin:
                raise HTTPException(
                    status_code=403,
                    detail="Administrator profiles can only be created or edited by an authorized Administrator or verified invitation.",
                )

        allowed = ALLOWED_FIELDS_BY_ROLE[role]
        ordered_spec = ROLE_ORDERED_FIELDS[role]
        raw_profile = dict(getattr(req, "current_profile", None) or {})
        initial_profile = {k: v for k, v in raw_profile.items() if k in allowed and v is not None and v != ""}
        profile = dict(initial_profile)

        user_input = (getattr(req, "user_input", None) or "").strip()
        last_field = getattr(req, "last_question_field", None)
        is_existing = bool(getattr(req, "is_existing_profile", False))
        mode = getattr(req, "mode", None) or ("ask_intent" if is_existing and not user_input else "create")

        detected_lang = AIService._detect_script_language(user_input, getattr(req, "language", None) or "en")
        lang_key = "kn" if detected_lang == "kn" else ("hi" if detected_lang == "hi" else "en")

        def compute_missing_and_progress(curr: Dict[str, Any]) -> Tuple[List[str], int]:
            all_keys = [f for f, _, _ in ordered_spec]
            miss = [f for f in all_keys if curr.get(f) in (None, "")]
            filled = len(all_keys) - len(miss)
            pct = int(round((filled / len(all_keys)) * 100)) if all_keys else 100
            return miss, pct

        missing, progress = compute_missing_and_progress(profile)

        # Handle existing user greeting before any input
        if is_existing and not user_input and mode == "ask_intent":
            summary_items = [f"{k.replace('_', ' ')}: {v}" for k, v in list(profile.items())[:4]]
            summary_str = ", ".join(summary_items) if summary_items else "basic account details"
            if lang_key == "kn":
                q = f"ನಮಸ್ಕಾರ! ನಿಮ್ಮ ಪ್ರಸ್ತುತ {role} ಪ್ರೊಫೈಲ್ ಲೋಡ್ ಆಗಿದೆ ({summary_str}). ಬಾಕಿ ವಿವರಗಳನ್ನು ಭರ್ತಿ ಮಾಡಬೇಕೇ ಅಥವಾ ನವೀಕರಿಸಬೇಕೇ?"
            elif lang_key == "hi":
                q = f"नमस्ते! आपकी मौजूदा {role} प्रोफ़ाइल लोड की गई है ({summary_str})। क्या आप छूटे विवरण भरना चाहते हैं या बदलाव करना चाहते हैं?"
            else:
                q = f"Welcome back! I loaded your {role} profile ({summary_str}). Would you like to fill missing details or update a specific field?"
            return {
                "reply": q,
                "voice_prompt": q,
                "updated_profile": profile,
                "pending_changes": [],
                "missing_fields": missing,
                "next_field": "intent_choice",
                "is_complete": len(missing) == 0,
                "detected_language": detected_lang,
                "spoken_summary": AIService._build_spoken_summary(profile, role, lang_key),
                "confirmation_required": False,
                "progress_percentage": progress,
                "mode": "ask_intent",
            }

        validation_warning: Optional[str] = None
        corrected_field: Optional[str] = None
        command_handled: Optional[str] = None

        def assign_field(field_name: str, raw_val: Any) -> Optional[str]:
            nonlocal validation_warning
            if field_name not in allowed:
                return None
            if isinstance(raw_val, (int, float)) and field_name in (
                "farm_size_acres", "farming_experience_years", "max_capacity_tonnes",
                "base_rate_per_km", "total_capacity_tonnes", "available_capacity_tonnes",
                "monthly_rate_per_quintal",
            ):
                text = str(raw_val)
            else:
                text = str(raw_val or "").strip()
            low = text.lower()

            if field_name == "farm_size_acres":
                num = AIService._extract_number(text)
                if num is None or num <= 0 or num > 100000:
                    validation_warning = "Please state a valid positive land area (greater than 0 up to 100,000)."
                    return None
                profile["farm_size_acres"] = num
                if "gunta" in low or "ಗುಂಟೆ" in text:
                    profile["land_unit"] = "guntas"
                elif "hectare" in low or "ಹೆಕ್ಟೇರ್" in text or "हेक्टेयर" in text:
                    profile["land_unit"] = "hectares"
                elif "bigha" in low or "बीघा" in text:
                    profile["land_unit"] = "bighas"
                else:
                    profile["land_unit"] = profile.get("land_unit") or "acres"
                return field_name

            if field_name == "farming_experience_years":
                num = AIService._extract_number(text)
                if num is None or num < 0 or num > 100:
                    validation_warning = "Please state a valid number of years between 0 and 100."
                    return None
                profile["farming_experience_years"] = int(num)
                return field_name

            if field_name in ("max_capacity_tonnes", "total_capacity_tonnes", "available_capacity_tonnes", "base_rate_per_km", "monthly_rate_per_quintal"):
                num = AIService._extract_number(text)
                if num is None or num < 0 or (field_name != "available_capacity_tonnes" and field_name != "monthly_rate_per_quintal" and num <= 0):
                    validation_warning = f"Please state a valid positive numeric value for {field_name.replace('_', ' ')}."
                    return None
                if field_name == "available_capacity_tonnes" and profile.get("total_capacity_tonnes") and num > float(profile["total_capacity_tonnes"]):
                    validation_warning = "Available capacity cannot exceed total storage capacity."
                    return None
                profile[field_name] = float(num)
                return field_name

            if field_name == "irrigation_type":
                profile["irrigation_type"] = AIService._normalize_irrigation(text) or AIService._clean_prefix(text)
                return field_name
            if field_name == "farming_method":
                profile["farming_method"] = AIService._normalize_farming_method(text) or AIService._clean_prefix(text)
                return field_name
            if field_name == "business_type":
                profile["business_type"] = AIService._normalize_business_type(text) or AIService._clean_prefix(text)
                return field_name
            if field_name == "preferred_language":
                norm_lang = AIService._normalize_language(text)
                profile["preferred_language"] = norm_lang or detected_lang
                return field_name
            if field_name in ("village", "district", "state"):
                AIService._parse_location_text(text, profile, field_name)
                return field_name
            if field_name in ("business_location", "address"):
                cleaned_loc = AIService._clean_prefix(text)
                profile[field_name] = cleaned_loc
                if not profile.get("location"):
                    profile["location"] = cleaned_loc
                return field_name

            cleaned_val = AIService._clean_prefix(text)
            if cleaned_val:
                profile[field_name] = cleaned_val[:250]
                return field_name
            return None

        # Process voice/chat commands & natural input
        if user_input:
            input_lower = user_input.lower()

            # 1. Read back summary command
            if any(cmd in input_lower for cmd in ["read my profile", "read back", "review profile", "profile summary"]) or "ಪ್ರೊಫೈಲ್ ಓದಿ" in user_input:
                command_handled = "read_profile"
                summary = AIService._build_spoken_summary(profile, role, lang_key)
                return {
                    "reply": summary,
                    "voice_prompt": summary,
                    "updated_profile": profile,
                    "pending_changes": [],
                    "missing_fields": missing,
                    "next_field": last_field,
                    "is_complete": len(missing) == 0,
                    "detected_language": detected_lang,
                    "spoken_summary": summary,
                    "confirmation_required": len(missing) == 0,
                    "progress_percentage": progress,
                    "mode": "update" if is_existing else mode,
                    "command_handled": command_handled,
                }

            # 2. Repeat current question
            if input_lower in ("repeat", "repeat question", "say again", "again") or "ಪುನರಾವರ್ತಿಸಿ" in user_input or "दोहराएं" in user_input:
                command_handled = "repeat"
                target_f = last_field if (last_field and any(f == last_field for f, _, _ in ordered_spec)) else (missing[0] if missing else ordered_spec[0][0])
                q_dict = next(q for f, q, _ in ordered_spec if f == target_f)
                q_txt = q_dict.get(lang_key, q_dict["en"])
                return {
                    "reply": q_txt,
                    "voice_prompt": q_txt,
                    "updated_profile": profile,
                    "pending_changes": [],
                    "missing_fields": missing,
                    "next_field": target_f,
                    "is_complete": len(missing) == 0,
                    "detected_language": detected_lang,
                    "progress_percentage": progress,
                    "mode": "update" if is_existing else mode,
                    "command_handled": command_handled,
                }

            # 3. Go back to previous question
            if any(cmd in input_lower for cmd in ["go back", "previous question", "back step"]) or "ಹಿಂದಕ್ಕೆ" in user_input:
                command_handled = "go_back"
                field_keys = [f for f, _, _ in ordered_spec]
                idx = field_keys.index(last_field) if last_field in field_keys else 0
                prev_field = field_keys[max(0, idx - 1)]
                q_dict = next(q for f, q, _ in ordered_spec if f == prev_field)
                q_txt = q_dict.get(lang_key, q_dict["en"])
                return {
                    "reply": f"Sure, going back. {q_txt}",
                    "voice_prompt": q_txt,
                    "updated_profile": profile,
                    "pending_changes": [],
                    "missing_fields": missing,
                    "next_field": prev_field,
                    "is_complete": len(missing) == 0,
                    "detected_language": detected_lang,
                    "progress_percentage": progress,
                    "mode": "update" if is_existing else mode,
                    "command_handled": command_handled,
                }

            # 4. Skip current question cleanly
            if input_lower in ("skip", "next", "skip question"):
                command_handled = "skip"
                rem = [f for f in missing if f != last_field]
                next_f = rem[0] if rem else (missing[0] if missing else None)
                if next_f:
                    q_dict = next(q for f, q, _ in ordered_spec if f == next_f)
                    q_txt = q_dict.get(lang_key, q_dict["en"])
                else:
                    q_txt = "No other unanswered questions remain. Please review your profile summary."
                return {
                    "reply": f"Skipped. {q_txt}",
                    "voice_prompt": q_txt,
                    "updated_profile": profile,
                    "pending_changes": [],
                    "missing_fields": missing,
                    "next_field": next_f,
                    "is_complete": len(missing) == 0,
                    "detected_language": detected_lang,
                    "progress_percentage": progress,
                    "mode": "update" if is_existing else mode,
                    "command_handled": command_handled,
                }

            # 5. Add / Remove item command for list fields (e.g., "add tomato", "remove onion")
            add_match = re.match(r"^(?:add|append)\s+([a-zA-Z0-9\s\-]+?)(?:\s+to\s+([a-zA-Z\s_]+))?$", input_lower)
            rem_match = re.match(r"^(?:remove|delete)\s+([a-zA-Z0-9\s\-]+?)(?:\s+from\s+([a-zA-Z\s_]+))?$", input_lower)
            if add_match or rem_match:
                default_list_field = {
                    "FARMER": "primary_crops",
                    "BUYER": "preferred_crops",
                    "TRANSPORT": "crop_categories_handled",
                    "STORAGE": "crop_categories_supported",
                }.get(role)
                if default_list_field and default_list_field in allowed:
                    item_val = (add_match.group(1) if add_match else rem_match.group(1)).strip().title()
                    existing_items = [x.strip() for x in str(profile.get(default_list_field) or "").split(",") if x.strip()]
                    if add_match:
                        if item_val.lower() not in [x.lower() for x in existing_items]:
                            existing_items.append(item_val)
                        command_handled = f"add_item:{item_val}"
                    else:
                        existing_items = [x for x in existing_items if x.lower() != item_val.lower()]
                        command_handled = f"remove_item:{item_val}"
                    profile[default_list_field] = ", ".join(existing_items)
                    corrected_field = default_list_field

            # 6. Explicit correction command (e.g., "Actually change my village to Hunsur")
            correction_keywords = [
                "change ", "actually ", "update ", "modify ", "correct ", "correction",
                "ಬದಲಾಯಿಸಿ", "ತಿದ್ದುಪಡಿ", "ನವೀಕರಿಸಿ", "बदल", "अपडेट", "सही",
            ]
            is_correction = (
                any(k in input_lower for k in correction_keywords)
                or last_field == "intent_choice"
            )

            if is_correction and not command_handled:
                target_map = {
                    "name": ["name", "ಹೆಸರು", "नाम"],
                    "village": ["village", "town", "ಗ್ರಾಮ", "ಊರು", "गांव"],
                    "district": ["district", "ಜಿಲ್ಲೆ", "जिला"],
                    "state": ["state", "ರಾಜ್ಯ", "राज्य"],
                    "farm_name": ["farm name", "ತೋಟದ ಹೆಸರು", "ಫಾರ್ಮ್"],
                    "farm_size_acres": ["land", "acre", "hectare", "gunta", "area", "farm size", "ಎಕರೆ", "ಜಮೀನು", "एकड़"],
                    "irrigation_type": ["irrigation", "water", "drip", "borewell", "ನೀರಾವರಿ", "सिंचाई"],
                    "farming_method": ["farming method", "method", "organic", "natural", "ಪದ್ಧತಿ", "विधि"],
                    "primary_crops": ["primary crop", "crops", "crop", "ಬೆಳೆ", "फसल"],
                    "crop_varieties": ["variety", "varieties", "ತಳಿ", "किस्म"],
                    "farming_experience_years": ["experience", "years", "ಅನುಭವ", "अनुभव"],
                    "preferred_language": ["language", "ಭಾಷೆ", "भाषा"],
                    "business_name": ["business name", "company", "ಕಂಪನಿ"],
                    "representative_name": ["representative", "contact person", "ಪ್ರತಿನಿಧಿ"],
                    "business_type": ["business type", "wholesaler", "retailer", "exporter", "processor"],
                    "business_location": ["business location", "city", "location"],
                    "preferred_crops": ["preferred crop", "crops to buy", "crops"],
                    "required_quantities": ["quantity", "quantities", "ಪ್ರಮಾಣ", "मात्रा"],
                    "purchasing_capacity": ["capacity", "purchasing capacity"],
                    "delivery_locations": ["delivery", "locations"],
                    "company_name": ["company", "fleet name", "organization"],
                    "vehicle_type": ["vehicle type", "truck", "van"],
                    "vehicle_number": ["vehicle number", "plate", "registration"],
                    "max_capacity_tonnes": ["capacity", "tonnes", "load"],
                    "operating_routes": ["routes", "operating routes"],
                    "base_rate_per_km": ["rate", "price", "km"],
                    "facility_name": ["facility", "warehouse name", "cold storage"],
                    "warehouse_type": ["warehouse type", "facility type"],
                    "monthly_rate_per_quintal": ["rate", "rent", "monthly"],
                    "temperature_management": ["temperature", "cold"],
                    "department": ["department"],
                    "designation": ["designation", "title"],
                    "managed_region": ["region", "jurisdiction"],
                }
                detected_target = None
                for field_key, kws in target_map.items():
                    if field_key in allowed and any(kw in input_lower for kw in kws):
                        detected_target = field_key
                        break

                if detected_target:
                    val_match = re.search(r"(?:\bto\b|\bas\b|\bis\b|=|:)\s+(.+)$", user_input, flags=re.IGNORECASE)
                    new_val = val_match.group(1).strip() if val_match else user_input
                    corrected_field = assign_field(detected_target, new_val)

            # 7. Standard question-answering & compound-statement extraction
            if not corrected_field and not command_handled:
                # Try intent resolution first when existing user asked create-vs-update
                if last_field == "intent_choice":
                    intent = AIService._detect_profile_intent(user_input)
                    if intent == "fill_missing":
                        mode = "update"
                        last_field = missing[0] if missing else None
                    elif intent == "update":
                        mode = "update"
                        reply = (
                            "Sure! Tell me what you want to update — for example, 'change primary crops to Tomato and Onion'."
                        )
                        return {
                            "reply": reply,
                            "voice_prompt": reply,
                            "updated_profile": profile,
                            "pending_changes": [],
                            "missing_fields": missing,
                            "next_field": "intent_choice",
                            "is_complete": len(missing) == 0,
                            "detected_language": detected_lang,
                            "progress_percentage": progress,
                            "mode": "update",
                        }
                    else:
                        last_field = missing[0] if missing else None

                # Compound split: "My name is X and I am from Y"
                if last_field == "name" and role == "FARMER":
                    comp_match = re.match(
                        r"^(?:my name is|name is|i am|call me)?\s*([^,\n]+?)\s+(?:and\s+)?(?:i\s+(?:am\s+)?(?:from|live\s+in)|from)\s+(.+)$",
                        user_input,
                        flags=re.IGNORECASE,
                    )
                    if comp_match:
                        assign_field("name", comp_match.group(1).strip())
                        AIService._parse_location_text(comp_match.group(2).strip(), profile, "village")
                    else:
                        assign_field("name", user_input)
                elif last_field == "farm_size_acres" and AIService._normalize_irrigation(user_input):
                    assign_field("farm_size_acres", user_input)
                    if "irrigation_type" in allowed and validation_warning is None:
                        profile["irrigation_type"] = AIService._normalize_irrigation(user_input)
                elif last_field == "total_capacity_tonnes" and role == "STORAGE":
                    assign_field("total_capacity_tonnes", user_input)
                    nums = re.findall(r"(\d+(?:\.\d+)?)", user_input)
                    if len(nums) >= 2 and float(nums[1]) <= float(nums[0]):
                        profile["available_capacity_tonnes"] = float(nums[1])
                elif last_field and last_field in allowed:
                    assign_field(last_field, user_input)
                elif missing:
                    # Optional local Ollama extraction when available; falls back cleanly to deterministic rule
                    ollama_parsed = ollama_generate_json(
                        prompt=(
                            f"User role: {role}. Current profile: {json.dumps(profile, ensure_ascii=False)}.\n"
                            f"Allowed fields: {sorted(allowed)}.\n"
                            f"User spoken/typed input: {user_input}\n"
                            "Extract ONLY fields explicitly mentioned by the user into JSON object `extracted_fields`. Never invent unmentioned values."
                        ),
                        system_instruction="Extract exact agricultural profile fields into JSON without guessing.",
                    )
                    extracted = (ollama_parsed or {}).get("extracted_fields") if isinstance(ollama_parsed, dict) else None
                    if isinstance(extracted, dict) and extracted:
                        for k, v in extracted.items():
                            if k in allowed and v not in (None, ""):
                                assign_field(k, v)
                    else:
                        assign_field(missing[0], user_input)

        # Optional local Ollama enrichment for additional regional languages
        if (
            user_input
            and not validation_warning
            and not corrected_field
            and not command_handled
            and detected_lang not in ("en", "kn", "hi")
            and last_field in allowed
        ):
            parsed = ollama_generate_json(
                prompt=(
                    f"Extract value for `{last_field}` (role={role}) from text in `{detected_lang}`: {user_input}. "
                    "Return JSON with key `value` cleanly preserved."
                ),
                system_instruction="Return strict JSON with key `value`.",
            )
            g_val = (parsed or {}).get("value") if isinstance(parsed, dict) else None
            if g_val:
                assign_field(last_field, g_val)

        # Recalculate missing, progress, and diff list
        missing, progress = compute_missing_and_progress(profile)
        pending_changes: List[Dict[str, Any]] = []
        for k, new_v in profile.items():
            old_v = initial_profile.get(k)
            if old_v != new_v:
                pending_changes.append(
                    {
                        "field": k,
                        "label": k.replace("_", " ").title(),
                        "old_value": old_v,
                        "new_value": new_v,
                        "action": "added" if old_v is None else "updated",
                    }
                )

        if validation_warning:
            return {
                "reply": f"{validation_warning} Please try again.",
                "voice_prompt": validation_warning,
                "updated_profile": profile,
                "pending_changes": pending_changes,
                "missing_fields": missing,
                "next_field": last_field,
                "is_complete": False,
                "detected_language": detected_lang,
                "confirmation_required": False,
                "progress_percentage": progress,
                "mode": "update" if is_existing else "create",
                "validation_warning": validation_warning,
            }

        if not missing:
            spoken_summary = AIService._build_spoken_summary(profile, role, lang_key)
            if lang_key == "kn":
                reply = f"ಅತ್ಯುತ್ತಮ! ನಿಮ್ಮ ಎಲ್ಲಾ {role} ವಿವರಗಳನ್ನು ಸಂಗ್ರಹಿಸಲಾಗಿದೆ. ದಯವಿಟ್ಟು ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಖಚಿತಪಡಿಸಲು ಉಳಿಸಿ."
            elif lang_key == "hi":
                reply = f"शानदार! आपकी सभी {role} प्रोफ़ाइल जानकारी एकत्र कर ली गई है। कृपया समीक्षा करें और पुष्टि करके सेव करें।"
            else:
                reply = f"Excellent! All your {role.title()} profile details are ready. Please review the summary and click Confirm to save."

            return {
                "reply": reply,
                "voice_prompt": spoken_summary,
                "spoken_summary": spoken_summary,
                "updated_profile": profile,
                "pending_changes": pending_changes,
                "missing_fields": [],
                "next_field": None,
                "is_complete": True,
                "confirmation_required": True,
                "detected_language": detected_lang,
                "progress_percentage": 100,
                "mode": "update" if is_existing else "create",
                "command_handled": command_handled,
            }

        next_field = missing[0]
        question_dict = next(q for f, q, _ in ordered_spec if f == next_field)
        next_q = question_dict.get(lang_key, question_dict["en"])

        if corrected_field:
            if lang_key == "kn":
                reply = f"ಸರಿ, {corrected_field} ಮಾಹಿತಿಯನ್ನು ನವೀಕರಿಸಲಾಗಿದೆ. {next_q}"
            elif lang_key == "hi":
                reply = f"ठीक है, जानकारी अपडेट कर दी गई है। {next_q}"
            else:
                reply = f"Got it, updated {corrected_field.replace('_', ' ')}. Next: {next_q}"
        elif user_input and last_field:
            if lang_key == "kn":
                reply = f"ಧನ್ಯವಾದಗಳು! {next_q}"
            elif lang_key == "hi":
                reply = f"धन्यवाद! {next_q}"
            else:
                reply = f"Thank you! {next_q}"
        else:
            reply = next_q

        return {
            "reply": reply,
            "voice_prompt": next_q,
            "updated_profile": profile,
            "pending_changes": pending_changes,
            "missing_fields": missing,
            "next_field": next_field,
            "is_complete": False,
            "confirmation_required": False,
            "detected_language": detected_lang,
            "progress_percentage": progress,
            "mode": "update" if is_existing else "create",
            "command_handled": command_handled,
        }
