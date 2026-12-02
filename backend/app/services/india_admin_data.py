"""Genuine Indian administrative location hierarchy (States/UTs, Districts, and Taluks) and alias normalization.

Contains strictly real-world Government of India / LGD / Census administrative names
and bidirectional alias maps so AGMARKNET/OGD legacy spellings (e.g. 'Mysore', 'Chattisgarh',
'Uttrakhand', 'Bangalore') reconcile cleanly with official/Nominatim names ('Mysuru',
'Chhattisgarh', 'Uttarakhand', 'Bengaluru Urban').

Zero dummy villages, zero dummy markets, zero synthetic prices.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple

# Official 28 States + 8 Union Territories of India
OFFICIAL_INDIAN_STATES: Tuple[str, ...] = (
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
    "Andaman and Nicobar Islands",
    "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi",
    "Jammu and Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
)

# Maps lowercase variant -> canonical official State/UT name
STATE_CANONICAL_MAP: Dict[str, str] = {
    s.lower(): s for s in OFFICIAL_INDIAN_STATES
}
STATE_CANONICAL_MAP.update(
    {
        "chattisgarh": "Chhattisgarh",
        "uttrakhand": "Uttarakhand",
        "uttaranchal": "Uttarakhand",
        "nct of delhi": "Delhi",
        "new delhi": "Delhi",
        "orissa": "Odisha",
        "pondicherry": "Puducherry",
        "jammu & kashmir": "Jammu and Kashmir",
        "andaman & nicobar islands": "Andaman and Nicobar Islands",
        "daman and diu": "Dadra and Nagar Haveli and Daman and Diu",
        "dadra and nagar haveli": "Dadra and Nagar Haveli and Daman and Diu",
    }
)

# Reverse raw variants (canonical lowercase -> set of raw lowercase aliases for matching OGD/DB rows)
STATE_RAW_ALIASES: Dict[str, Set[str]] = {
    "chhattisgarh": {"chhattisgarh", "chattisgarh"},
    "uttarakhand": {"uttarakhand", "uttrakhand", "uttaranchal"},
    "delhi": {"delhi", "nct of delhi", "new delhi"},
    "odisha": {"odisha", "orissa"},
    "puducherry": {"puducherry", "pondicherry"},
    "jammu and kashmir": {"jammu and kashmir", "jammu & kashmir"},
}

# Genuine Indian administrative districts by canonical state (covering all major states & UTs)
OFFICIAL_DISTRICTS_BY_STATE: Dict[str, List[str]] = {
    "Andhra Pradesh": [
        "Alluri Sitharama Raju", "Anakapalli", "Ananthapuramu", "Annamayya", "Bapatla",
        "Chittoor", "Dr. B.R. Ambedkar Konaseema", "East Godavari", "Eluru", "Guntur",
        "Kakinada", "Krishna", "Kurnool", "Nandyal", "NTR", "Palnadu",
        "Parvathipuram Manyam", "Prakasam", "Sri Potti Sriramulu Nellore", "Sri Sathya Sai",
        "Srikakulam", "Tirupati", "Visakhapatnam", "Vizianagaram", "West Godavari", "YSR Kadapa",
    ],
    "Arunachal Pradesh": [
        "Anjaw", "Changlang", "Dibang Valley", "East Kameng", "East Siang", "Itanagar Capital Complex",
        "Kamle", "Kra Daadi", "Kurung Kumey", "Lepa Rada", "Lohit", "Longding",
        "Lower Dibang Valley", "Lower Siang", "Lower Subansiri", "Namsai", "Pakke Kessang",
        "Papum Pare", "Shi Yomi", "Siang", "Tawang", "Tirap", "Upper Siang",
        "Upper Subansiri", "West Kameng", "West Siang",
    ],
    "Assam": [
        "Baksa", "Barpeta", "Biswanath", "Bongaigaon", "Cachar", "Charaideo", "Chirang",
        "Darrang", "Dhemaji", "Dhubri", "Dibrugarh", "Dima Hasao", "Goalpara", "Golaghat",
        "Hailakandi", "Hojai", "Jorhat", "Kamrup", "Kamrup Metropolitan", "Karbi Anglong",
        "Karimganj", "Kokrajhar", "Lakhimpur", "Majuli", "Morigaon", "Nagaon", "Nalbari",
        "Sivasagar", "Sonitpur", "South Salmara-Mankachar", "Tinsukia", "Udalguri", "West Karbi Anglong",
    ],
    "Bihar": [
        "Araria", "Arwal", "Aurangabad", "Banka", "Begusarai", "Bhagalpur", "Bhojpur",
        "Buxar", "Darbhanga", "East Champaran", "Gaya", "Gopalganj", "Jamui", "Jehanabad",
        "Kaimur", "Katihar", "Khagaria", "Kishanganj", "Lakhisarai", "Madhepura",
        "Madhubani", "Munger", "Muzaffarpur", "Nalanda", "Nawada", "Patna", "Purnia",
        "Rohtas", "Saharsa", "Samastipur", "Saran", "Sheikhpura", "Sheohar", "Sitamarhi",
        "Siwan", "Supaul", "Vaishali", "West Champaran",
    ],
    "Chhattisgarh": [
        "Balod", "Baloda Bazar", "Balrampur", "Bastar", "Bemetara", "Bijapur", "Bilaspur",
        "Dantewada", "Dhamtari", "Durg", "Gariaband", "Gaurela-Pendra-Marwahi", "Janjgir-Champa",
        "Jashpur", "Kabirdham", "Kanker", "Kondagaon", "Korba", "Korea", "Mahasamund",
        "Mungeli", "Narayanpur", "Raigarh", "Raipur", "Rajnandgaon", "Sukma", "Surajpur", "Surguja",
    ],
    "Goa": ["North Goa", "South Goa"],
    "Gujarat": [
        "Ahmedabad", "Amreli", "Anand", "Aravalli", "Banaskantha", "Bharuch", "Bhavnagar",
        "Botad", "Chhota Udaipur", "Dahod", "Dang", "Devbhoomi Dwarka", "Gandhinagar",
        "Gir Somnath", "Jamnagar", "Junagadh", "Kheda", "Kutch", "Mahisagar", "Mehsana",
        "Morbi", "Narmada", "Navsari", "Panchmahal", "Patan", "Porbandar", "Rajkot",
        "Sabarkantha", "Surat", "Surendranagar", "Tapi", "Vadodara", "Valsad",
    ],
    "Haryana": [
        "Ambala", "Bhiwani", "Charkhi Dadri", "Faridabad", "Fatehabad", "Gurugram",
        "Hisar", "Jhajjar", "Jind", "Kaithal", "Karnal", "Kurukshetra", "Mahendragarh",
        "Nuh", "Palwal", "Panchkula", "Panipat", "Rewari", "Rohtak", "Sirsa", "Sonipat", "Yamunanagar",
    ],
    "Himachal Pradesh": [
        "Bilaspur", "Chamba", "Hamirpur", "Kangra", "Kinnaur", "Kullu",
        "Lahaul and Spiti", "Mandi", "Shimla", "Sirmaur", "Solan", "Una",
    ],
    "Jharkhand": [
        "Bokaro", "Chatra", "Deoghar", "Dhanbad", "Dumka", "East Singhbhum", "Garhwa",
        "Giridih", "Godda", "Gumla", "Hazaribagh", "Jamtara", "Khunti", "Koderma",
        "Latehar", "Lohardaga", "Pakur", "Palamu", "Ramgarh", "Ranchi", "Sahibganj",
        "Seraikela Kharsawan", "Simdega", "West Singhbhum",
    ],
    "Karnataka": [
        "Bagalkot", "Ballari", "Belagavi", "Bengaluru Rural", "Bengaluru Urban", "Bidar",
        "Chamarajanagara", "Chikkaballapura", "Chikkamagaluru", "Chitradurga",
        "Dakshina Kannada", "Davanagere", "Dharwad", "Gadag", "Hassan", "Haveri",
        "Kalaburagi", "Kodagu", "Kolar", "Koppal", "Mandya", "Mysuru", "Raichur",
        "Ramanagara", "Shivamogga", "Tumakuru", "Udupi", "Uttara Kannada",
        "Vijayanagara", "Vijayapura", "Yadgir",
    ],
    "Kerala": [
        "Alappuzha", "Ernakulam", "Idukki", "Kannur", "Kasaragod", "Kollam", "Kottayam",
        "Kozhikode", "Malappuram", "Palakkad", "Pathanamthitta", "Thiruvananthapuram",
        "Thrissur", "Wayanad",
    ],
    "Madhya Pradesh": [
        "Agar Malwa", "Alirajpur", "Anuppur", "Ashoknagar", "Balaghat", "Barwani", "Betul",
        "Bhind", "Bhopal", "Burhanpur", "Chhatarpur", "Chhindwara", "Damoh", "Datia",
        "Dewas", "Dhar", "Dindori", "Guna", "Gwalior", "Harda", "Narmadapuram", "Indore",
        "Jabalpur", "Jhabua", "Katni", "Khandwa", "Khargone", "Mandla", "Mandsaur",
        "Morena", "Narsinghpur", "Neemuch", "Niwari", "Panna", "Raisen", "Rajgarh",
        "Ratlam", "Rewa", "Sagar", "Satna", "Sehore", "Seoni", "Shahdol", "Shajapur",
        "Sheopur", "Shivpuri", "Sidhi", "Singrauli", "Tikamgarh", "Ujjain", "Umaria", "Vidisha",
    ],
    "Maharashtra": [
        "Ahilyanagar", "Akola", "Amravati", "Beed", "Bhandara", "Buldhana", "Chandrapur",
        "Chhatrapati Sambhajinagar", "Dharashiv", "Dhule", "Gadchiroli", "Gondia", "Hingoli",
        "Jalgaon", "Jalna", "Kolhapur", "Latur", "Mumbai City", "Mumbai Suburban", "Nagpur",
        "Nanded", "Nandurbar", "Nashik", "Palghar", "Parbhani", "Pune", "Raigad",
        "Ratnagiri", "Sangli", "Satara", "Sindhudurg", "Solapur", "Thane", "Wardha",
        "Washim", "Yavatmal",
    ],
    "Manipur": [
        "Bishnupur", "Chandel", "Churachandpur", "Imphal East", "Imphal West", "Jiribam",
        "Kakching", "Kamjong", "Kangpokpi", "Noney", "Pherzawl", "Senapati",
        "Tamenglong", "Tengnoupal", "Thoubal", "Ukhrul",
    ],
    "Meghalaya": [
        "East Garo Hills", "East Jaintia Hills", "East Khasi Hills", "Eastern West Khasi Hills",
        "North Garo Hills", "Ri Bhoi", "South Garo Hills", "South West Garo Hills",
        "South West Khasi Hills", "West Garo Hills", "West Jaintia Hills", "West Khasi Hills",
    ],
    "Mizoram": [
        "Aizawl", "Champhai", "Hnahthial", "Khawzawl", "Kolasib", "Lawngtlai",
        "Lunglei", "Mamit", "Saiha", "Saitual", "Serchhip",
    ],
    "Nagaland": [
        "Chümoukedima", "Dimapur", "Kiphire", "Kohima", "Longleng", "Mokokchung",
        "Mon", "Niuland", "Noklak", "Peren", "Phek", "Shamator", "Tseminyü", "Tuensang", "Wokha", "Zünheboto",
    ],
    "Odisha": [
        "Angul", "Balangir", "Balasore", "Bargarh", "Bhadrak", "Boudh", "Cuttack",
        "Deogarh", "Dhenkanal", "Gajapati", "Ganjam", "Jagatsinghpur", "Jajpur",
        "Jharsuguda", "Kalahandi", "Kandhamal", "Kendrapara", "Kendujhar", "Khordha",
        "Koraput", "Malkangiri", "Mayurbhanj", "Nabarangpur", "Nayagarh", "Nuapada",
        "Puri", "Rayagada", "Sambalpur", "Subarnapur", "Sundargarh",
    ],
    "Punjab": [
        "Amritsar", "Barnala", "Bathinda", "Faridkot", "Fatehgarh Sahib", "Fazilka",
        "Ferozepur", "Gurdaspur", "Hoshiarpur", "Jalandhar", "Kapurthala", "Ludhiana",
        "Malerkotla", "Mansa", "Moga", "Pathankot", "Patiala", "Rupnagar",
        "Sahibzada Ajit Singh Nagar", "Sangrur", "Shahid Bhagat Singh Nagar",
        "Sri Muktsar Sahib", "Tarn Taran",
    ],
    "Rajasthan": [
        "Ajmer", "Alwar", "Banswara", "Baran", "Barmer", "Bharatpur", "Bhilwara",
        "Bikaner", "Bundi", "Chittorgarh", "Churu", "Dausa", "Dholpur", "Dungarpur",
        "Hanumangarh", "Jaipur", "Jaisalmer", "Jalore", "Jhalawar", "Jhunjhunu",
        "Jodhpur", "Karauli", "Kota", "Nagaur", "Pali", "Pratapgarh", "Rajsamand",
        "Sawai Madhopur", "Sikar", "Sirohi", "Sri Ganganagar", "Tonk", "Udaipur",
    ],
    "Sikkim": ["Gangtok", "Gyalshing", "Mangan", "Namchi", "Pakyong", "Soreng"],
    "Tamil Nadu": [
        "Ariyalur", "Chengalpattu", "Chennai", "Coimbatore", "Cuddalore", "Dharmapuri",
        "Dindigul", "Erode", "Kallakurichi", "Kanchipuram", "Kanniyakumari", "Karur",
        "Krishnagiri", "Madurai", "Mayiladuthurai", "Nagapattinam", "Namakkal", "Nilgiris",
        "Perambalur", "Pudukkottai", "Ramanathapuram", "Ranipet", "Salem", "Sivaganga",
        "Tenkasi", "Thanjavur", "Theni", "Thoothukudi", "Tiruchirappalli", "Tirunelveli",
        "Tirupathur", "Tiruppur", "Tiruvallur", "Tiruvannamalai", "Tiruvarur", "Vellore",
        "Viluppuram", "Virudhunagar",
    ],
    "Telangana": [
        "Adilabad", "Bhadradri Kothagudem", "Hanumakonda", "Hyderabad", "Jagtial",
        "Jangaon", "Jayashankar Bhupalpally", "Jogulamba Gadwal", "Kamareddy",
        "Karimnagar", "Khammam", "Kumuram Bheem Asifabad", "Mahabubabad",
        "Mahabubnagar", "Mancherial", "Medak", "Medchal-Malkajgiri", "Mulugu",
        "Nagarkurnool", "Nalgonda", "Narayanpet", "Nirmal", "Nizamabad",
        "Peddapalli", "Rajanna Sircilla", "Rangareddy", "Sangareddy", "Siddipet",
        "Suryapet", "Vikarabad", "Wanaparthy", "Warangal", "Yadadri Bhuvanagiri",
    ],
    "Tripura": [
        "Dhalai", "Gomati", "Khowai", "North Tripura", "Sepahijala",
        "South Tripura", "Unakoti", "West Tripura",
    ],
    "Uttar Pradesh": [
        "Agra", "Aligarh", "Ambedkar Nagar", "Amethi", "Amroha", "Auraiya", "Ayodhya",
        "Azamgarh", "Baghpat", "Bahraich", "Ballia", "Balrampur", "Banda", "Barabanki",
        "Bareilly", "Basti", "Bhadohi", "Bijnor", "Budaun", "Bulandshahr", "Chandauli",
        "Chitrakoot", "Deoria", "Etah", "Etawah", "Farrukhabad", "Fatehpur", "Firozabad",
        "Gautam Buddha Nagar", "Ghaziabad", "Ghazipur", "Gonda", "Gorakhpur", "Hamirpur",
        "Hapur", "Hardoi", "Hathras", "Jalaun", "Jaunpur", "Jhansi", "Kannauj",
        "Kanpur Dehat", "Kanpur Nagar", "Kasganj", "Kaushambi", "Kushinagar",
        "Lakhimpur Kheri", "Lalitpur", "Lucknow", "Maharajganj", "Mahoba", "Mainpuri",
        "Mathura", "Mau", "Meerut", "Mirzapur", "Moradabad", "Muzaffarnagar",
        "Pilibhit", "Pratapgarh", "Prayagraj", "Raebareli", "Rampur", "Saharanpur",
        "Sambhal", "Sant Kabir Nagar", "Shahjahanpur", "Shamli", "Shravasti",
        "Siddharthnagar", "Sitapur", "Sonbhadra", "Sultanpur", "Unnao", "Varanasi",
    ],
    "Uttarakhand": [
        "Almora", "Bageshwar", "Chamoli", "Champawat", "Dehradun", "Haridwar",
        "Nainital", "Pauri Garhwal", "Pithoragarh", "Rudraprayag", "Tehri Garhwal",
        "Udham Singh Nagar", "Uttarkashi",
    ],
    "West Bengal": [
        "Alipurduar", "Bankura", "Birbhum", "Cooch Behar", "Dakshin Dinajpur",
        "Darjeeling", "Hooghly", "Howrah", "Jalpaiguri", "Jhargram", "Kalimpong",
        "Kolkata", "Malda", "Murshidabad", "Nadia", "North 24 Parganas",
        "Paschim Bardhaman", "Paschim Medinipur", "Purba Bardhaman", "Purba Medinipur",
        "Purulia", "South 24 Parganas", "Uttar Dinajpur",
    ],
    "Andaman and Nicobar Islands": ["Nicobar", "North and Middle Andaman", "South Andaman"],
    "Chandigarh": ["Chandigarh"],
    "Dadra and Nagar Haveli and Daman and Diu": ["Dadra and Nagar Haveli", "Daman", "Diu"],
    "Delhi": [
        "Central Delhi", "Delhi", "East Delhi", "New Delhi", "North Delhi",
        "North East Delhi", "North West Delhi", "Shahdara", "South Delhi",
        "South East Delhi", "South West Delhi", "West Delhi",
    ],
    "Jammu and Kashmir": [
        "Anantnag", "Bandipora", "Baramulla", "Budgam", "Doda", "Ganderbal", "Jammu",
        "Kathua", "Kishtwar", "Kulgam", "Kupwara", "Poonch", "Pulwama", "Rajouri",
        "Ramban", "Reasi", "Samba", "Shopian", "Srinagar", "Udhampur",
    ],
    "Ladakh": ["Kargil", "Leh"],
    "Lakshadweep": ["Lakshadweep"],
    "Puducherry": ["Karaikal", "Mahe", "Puducherry", "Yanam"],
}

# Maps (canonical_state_lower, variant_district_lower) -> canonical_district
# AND global district variant -> canonical_district when unambiguous
DISTRICT_ALIASES: Dict[str, str] = {
    "chittor": "Chittoor",
    "cuddapah": "YSR Kadapa",
    "kadapa": "YSR Kadapa",
    "ananthapur": "Ananthapuramu",
    "east champaran/ motihari": "East Champaran",
    "balodabazar": "Baloda Bazar",
    "janjgir": "Janjgir-Champa",
    "koria": "Korea",
    "junagarh": "Junagadh",
    "kachchh": "Kutch",
    "vadodara(baroda)": "Vadodara",
    "gurgaon": "Gurugram",
    "hissar": "Hisar",
    "jhajar": "Jhajjar",
    "mahendragarh-narnaul": "Mahendragarh",
    "mewat": "Nuh",
    "yamuna nagar": "Yamunanagar",
    "badgam": "Budgam",
    "bangalore": "Bengaluru Urban",
    "bengaluru": "Bengaluru Urban",
    "bangalore urban": "Bengaluru Urban",
    "bangalore rural": "Bengaluru Rural",
    "bellary": "Ballari",
    "belgaum": "Belagavi",
    "chamrajnagar": "Chamarajanagara",
    "chamarajanagar": "Chamarajanagara",
    "chikmagalur": "Chikkamagaluru",
    "chikkaballapur": "Chikkaballapura",
    "davangere": "Davanagere",
    "gulbarga": "Kalaburagi",
    "mangalore(dakshin kannad)": "Dakshina Kannada",
    "dakshina kannada": "Dakshina Kannada",
    "mysore": "Mysuru",
    "shimoga": "Shivamogga",
    "tumkur": "Tumakuru",
    "bijapur": "Vijayapura",
    "kasargod": "Kasaragod",
    "kozhikode(calicut)": "Kozhikode",
    "palakad": "Palakkad",
    "thirssur": "Thrissur",
    "badwani": "Barwani",
    "ahmednagar": "Ahilyanagar",
    "aurangabad": "Chhatrapati Sambhajinagar",
    "mumbai": "Mumbai City",
    "osmanabad": "Dharashiv",
    "sholapur": "Solapur",
    "vashim": "Washim",
    "bolangir": "Balangir",
    "keonjhar": "Kendujhar",
    "mayurbhanja": "Mayurbhanj",
    "nowarangpur": "Nabarangpur",
    "sundergarh": "Sundargarh",
    "bhatinda": "Bathinda",
    "fatehgarh": "Fatehgarh Sahib",
    "ferozpur": "Ferozepur",
    "mohali": "Sahibzada Ajit Singh Nagar",
    "muktsar": "Sri Muktsar Sahib",
    "tarntaran": "Tarn Taran",
    "kapurthala": "Kapurthala",
    "ganganagar": "Sri Ganganagar",
    "jhunjunu": "Jhunjhunu",
    "rajasamand": "Rajsamand",
    "nagercoil (kannyiakumari)": "Kanniyakumari",
    "kanyakumari": "Kanniyakumari",
    "thiruvannamalai": "Tiruvannamalai",
    "villupuram": "Viluppuram",
    "jagityal": "Jagtial",
    "mahbubnagar": "Mahabubnagar",
    "ranga reddy": "Rangareddy",
    "south district": "South Tripura",
    "allahabad": "Prayagraj",
    "ambedkarnagar": "Ambedkar Nagar",
    "badaun": "Budaun",
    "bulandshahar": "Bulandshahr",
    "faizabad": "Ayodhya",
    "farukhabad": "Farrukhabad",
    "jalaun (orai)": "Jalaun",
    "jyotiba phule nagar": "Amroha",
    "kannuj": "Kannauj",
    "kanpur": "Kanpur Nagar",
    "khiri (lakhimpur)": "Lakhimpur Kheri",
    "lakhimpur": "Lakhimpur Kheri",
    "mau(maunathbhanjan)": "Mau",
    "muradabad": "Moradabad",
    "pillibhit": "Pilibhit",
    "raebarelli": "Raebareli",
    "siddharth nagar": "Siddharthnagar",
    "dehradoon": "Dehradun",
    "garhwal (pauri)": "Pauri Garhwal",
    "nanital": "Nainital",
    "udhamsinghnagar": "Udham Singh Nagar",
    "coochbehar": "Cooch Behar",
    "medinipur(e)": "Purba Medinipur",
    "sounth 24 parganas": "South 24 Parganas",
}

# Genuine Indian Taluks / Sub-districts for supported agricultural districts (official LGD / Revenue subdivisions).
# Districts not listed here fall back to live OpenStreetMap Nominatim lookup and if unsupported report taluks_supported=False.
SUPPORTED_TALUKS_BY_DISTRICT: Dict[Tuple[str, str], List[str]] = {
    ("Karnataka", "Kolar"): ["Bangarapet", "Kolar", "Kolar Gold Fields", "Malur", "Mulbagal", "Srinivaspur"],
    ("Karnataka", "Chikkaballapura"): ["Bagepalli", "Chelur", "Chikkaballapura", "Chintamani", "Gauribidanur", "Gudibanda", "Manchenahalli", "Sidlaghatta"],
    ("Karnataka", "Mysuru"): ["Hunsur", "Krishnarajanagara", "Mysuru", "Nanjangud", "Periyapatna", "Saligrama", "Saragur", "T. Narasipura"],
    ("Karnataka", "Mandya"): ["Krishnarajapet", "Maddur", "Malavalli", "Mandya", "Nagamangala", "Pandavapura", "Srirangapattana"],
    ("Karnataka", "Bengaluru Urban"): ["Anekal", "Bengaluru East", "Bengaluru North", "Bengaluru South", "Yelahanka"],
    ("Karnataka", "Bengaluru Rural"): ["Devanahalli", "Doddaballapura", "Hoskote", "Nelamangala"],
    ("Karnataka", "Ramanagara"): ["Channapatna", "Harohalli", "Kanakapura", "Magadi", "Ramanagara"],
    ("Karnataka", "Tumakuru"): ["Chiknayakanahalli", "Gubbi", "Koratagere", "Kunigal", "Madhugiri", "Pavagada", "Sira", "Tiptur", "Tumakuru", "Turuvekere"],
    ("Karnataka", "Hassan"): ["Alur", "Arkalgud", "Arsikere", "Belur", "Channarayapatna", "Hassan", "Holenarasipura", "Sakleshpur"],
    ("Karnataka", "Haveri"): ["Byadgi", "Hanagal", "Haveri", "Hirekerur", "Ranebennur", "Rattihalli", "Savanur", "Shiggaon"],
    ("Karnataka", "Dharwad"): ["Alnavar", "Annigeri", "Dharwad", "Hubballi", "Hubballi Urban", "Kalghatgi", "Kundgol", "Navalgund"],
    ("Karnataka", "Belagavi"): ["Athani", "Bailhongal", "Belagavi", "Chikkodi", "Gokak", "Hukkeri", "Kagwad", "Khanapur", "Kittur", "Mudalagi", "Nippani", "Ramdurg", "Raybag", "Saundatti"],
    ("Karnataka", "Davanagere"): ["Channagiri", "Davanagere", "Harihara", "Honnali", "Jagalur", "Nyamathi"],
    ("Karnataka", "Ballari"): ["Ballari", "Kampli", "Kurugodu", "Sandur", "Siruguppa"],
    ("Karnataka", "Shivamogga"): ["Bhadravati", "Hosanagara", "Sagara", "Shikaripura", "Shivamogga", "Soraba", "Thirthahalli"],
    ("Karnataka", "Dakshina Kannada"): ["Bantwal", "Beltangady", "Kadaba", "Mangaluru", "Moodabidri", "Mulki", "Puttur", "Sullia", "Ullal"],
    ("Karnataka", "Chikkamagaluru"): ["Ajjampura", "Chikkamagaluru", "Kadur", "Kalasa", "Koppa", "Mudigere", "Narasimharajapura", "Sringeri", "Tarikere"],
    ("Karnataka", "Chamarajanagara"): ["Chamarajanagara", "Gundlupet", "Hanur", "Kollegal", "Yelandur"],
    ("Karnataka", "Gadag"): ["Gajendragad", "Gadag", "Laxmeshwar", "Mundargi", "Nargund", "Ron", "Shirahatti"],
    ("Karnataka", "Kalaburagi"): ["Afzalpur", "Aland", "Chincholi", "Chittapur", "Kalaburagi", "Kalagi", "Kamalapura", "Jevargi", "Sedam", "Shahabad", "Yadrami"],
    ("Karnataka", "Raichur"): ["Devadurga", "Lingsugur", "Manvi", "Maski", "Raichur", "Sindhanur", "Sirwar"],
    ("Karnataka", "Koppal"): ["Gangavathi", "Kanakagiri", "Karatagi", "Koppal", "Kukanoor", "Kushtagi", "Yelburga"],
    ("Maharashtra", "Nashik"): ["Baglan", "Chandwad", "Deola", "Dindori", "Igatpuri", "Kalwan", "Malegaon", "Nandgaon", "Nashik", "Niphad", "Peth", "Sinnar", "Surgana", "Trimbakeshwar", "Yeola"],
    ("Maharashtra", "Pune"): ["Ambegaon", "Baramati", "Bhor", "Daund", "Haveli", "Indapur", "Junnar", "Khed", "Maval", "Mulshi", "Pune City", "Purandar", "Shirur", "Velhe"],
    ("Maharashtra", "Ahilyanagar"): ["Akole", "Jamkhed", "Karjat", "Kopargaon", "Nagar", "Nevasa", "Parner", "Pathardi", "Rahata", "Rahuri", "Sangamner", "Shevgaon", "Shrigonda", "Shrirampur"],
    ("Maharashtra", "Satara"): ["Jaoli", "Karad", "Khandala", "Khatav", "Koregaon", "Mahabaleshwar", "Man", "Patan", "Phaltan", "Satara", "Wai"],
    ("Maharashtra", "Kolhapur"): ["Ajra", "Bavda", "Bhudargad", "Chandgad", "Gadhinglaj", "Hatkanangle", "Kagal", "Karvir", "Panhala", "Radhanagari", "Shahuwadi", "Shirol"],
    ("Maharashtra", "Nagpur"): ["Bhiwapur", "Hingna", "Kalameshwar", "Kamptee", "Katol", "Kuhi", "Mauda", "Nagpur Rural", "Nagpur Urban", "Narkhed", "Parseoni", "Ramtek", "Saoner", "Umred"],
    ("Tamil Nadu", "Chennai"): ["Alandur", "Ambattur", "Aminjikarai", "Ayanavaram", "Egmore", "Guindy", "Madhavaram", "Maduravoyal", "Mambalam", "Mylapore", "Perambur", "Purasawalkam", "Sholinganallur", "Thiruvottiyur", "Tondiarpet", "Velachery"],
    ("Tamil Nadu", "Coimbatore"): ["Anaimalai", "Annur", "Coimbatore North", "Coimbatore South", "Kinathukadavu", "Madukkarai", "Mettupalayam", "Perur", "Pollachi", "Sulur", "Valparai"],
    ("Tamil Nadu", "Erode"): ["Anthiyur", "Bhavani", "Erode", "Gobichettipalayam", "Kodumudi", "Modakkurichi", "Nambiyur", "Perundurai", "Sathyamangalam", "Thalavadi"],
    ("Tamil Nadu", "Salem"): ["Attur", "Edappadi", "Gangavalli", "Kadayampatti", "Mettur", "Omalur", "Pethanaickenpalayam", "Salem", "Salem South", "Salem West", "Sankari", "Thalaivasal", "Vazhapadi", "Yercaud"],
    ("Andhra Pradesh", "Chittoor"): ["Baireddipalle", "Bangarupalem", "Chittoor", "Chowdepalle", "Gangadhara Nellore", "Gangavaram", "Gudipala", "Irala", "Karvetinagar", "Kuppam", "Nagari", "Nindra", "Palmaner", "Penumuru", "Punganur", "Puthalapattu", "Ramakuppam", "Rompicherla", "Santhipuram", "Sodam", "Somala", "Srirangarajapuram", "Thavanampalle", "Vedurukuppam", "Venkatagirikota", "Vijayapuram", "Yadamarri"],
    ("Andhra Pradesh", "Kurnool"): ["Adoni", "Alur", "Aspari", "C.Belagal", "Chippagiri", "Devanakonda", "Gonegandla", "Gudur", "Halaharvi", "Holagunda", "Kallur", "Kodumur", "Kosigi", "Kowthalam", "Krishnagiri", "Kurnool", "Maddikera East", "Mantralayam", "Nandavaram", "Orvakal", "Pattikonda", "Pedda Kadubur", "Tuggali", "Veldurthi", "Yemmiganur"],
    ("Telangana", "Adilabad"): ["Adilabad Rural", "Adilabad Urban", "Bazarhathnoor", "Bela", "Boath", "Bheempur", "Gadiguda", "Gudihathnoor", "Ichoda", "Inderavelly", "Jainath", "Mavala", "Narnoor", "Neradigonda", "Sirikonda", "Talamadugu", "Tamsi", "Utnoor"],
    ("Madhya Pradesh", "Sehore"): ["Ashta", "Budni", "Ichhawar", "Jawar", "Nasrullaganj", "Rehti", "Sehore", "Shyampur"],
    ("Rajasthan", "Kota"): ["Digod", "Kanwas", "Ladpura", "Pipalda", "Ramganj Mandi", "Sangod"],
    ("Punjab", "Amritsar"): ["Ajnala", "Amritsar-I", "Amritsar-II", "Baba Bakala", "Lopoke", "Majitha"],
    ("Gujarat", "Rajkot"): ["Dhoraji", "Gondal", "Jamkandorna", "Jasdan", "Jetpur", "Kotda Sangani", "Lodhika", "Paddhari", "Rajkot", "Upleta", "Vinchhiya"],
    ("Uttar Pradesh", "Agra"): ["Agra", "Bah", "Etmadpur", "Fatehabad", "Kheragarh", "Kiraoli"],
}

# Maps (state, district) -> extra OGD raw district names that belong to that canonical district
# Example: in OGD XML, "Bangalore" holds markets for Bengaluru Urban & Ramanagara; "Kolar" holds Chintamani.
DISTRICT_QUERY_ALIASES: Dict[str, Set[str]] = {
    "bengaluru urban": {"bengaluru urban", "bengaluru", "bangalore", "bangalore urban"},
    "bengaluru rural": {"bengaluru rural", "bangalore rural", "bangalore"},
    "ramanagara": {"ramanagara", "bangalore"},
    "mysuru": {"mysuru", "mysore"},
    "belagavi": {"belagavi", "belgaum"},
    "ballari": {"ballari", "bellary"},
    "chamarajanagara": {"chamarajanagara", "chamrajnagar", "chamarajanagar"},
    "chikkamagaluru": {"chikkamagaluru", "chikmagalur"},
    "chikkaballapura": {"chikkaballapura", "chikkaballapur"},
    "dakshina kannada": {"dakshina kannada", "mangalore(dakshin kannad)", "mangaluru"},
    "davanagere": {"davanagere", "davangere"},
    "kalaburagi": {"kalaburagi", "gulbarga"},
    "shivamogga": {"shivamogga", "shimoga"},
    "tumakuru": {"tumakuru", "tumkur"},
    "vijayapura": {"vijayapura", "bijapur"},
    "ysr kadapa": {"ysr kadapa", "cuddapah", "kadapa"},
    "chittoor": {"chittoor", "chittor"},
    "ananthapuramu": {"ananthapuramu", "ananthapur"},
    "ahilyanagar": {"ahilyanagar", "ahmednagar"},
    "chhatrapati sambhajinagar": {"chhatrapati sambhajinagar", "aurangabad"},
    "dharashiv": {"dharashiv", "osmanabad"},
    "mumbai city": {"mumbai city", "mumbai"},
    "solapur": {"solapur", "sholapur"},
    "washim": {"washim", "vashim"},
    "gurugram": {"gurugram", "gurgaon"},
    "hisar": {"hisar", "hissar"},
    "jhajjar": {"jhajjar", "jhajar"},
    "mahendragarh": {"mahendragarh", "mahendragarh-narnaul"},
    "nuh": {"nuh", "mewat"},
    "yamunanagar": {"yamunanagar", "yamuna nagar"},
    "prayagraj": {"prayagraj", "allahabad"},
    "ayodhya": {"ayodhya", "faizabad"},
    "ambedkar nagar": {"ambedkar nagar", "ambedkarnagar"},
    "budaun": {"budaun", "badaun"},
    "bulandshahr": {"bulandshahr", "bulandshahar"},
    "farrukhabad": {"farrukhabad", "farukhabad"},
    "jalaun": {"jalaun", "jalaun (orai)"},
    "amroha": {"amroha", "jyotiba phule nagar"},
    "kannauj": {"kannauj", "kannuj"},
    "kanpur nagar": {"kanpur nagar", "kanpur"},
    "lakhimpur kheri": {"lakhimpur kheri", "khiri (lakhimpur)", "lakhimpur"},
    "mau": {"mau", "mau(maunathbhanjan)"},
    "moradabad": {"moradabad", "muradabad"},
    "pilibhit": {"pilibhit", "pillibhit"},
    "raebareli": {"raebareli", "raebarelli"},
    "siddharthnagar": {"siddharthnagar", "siddharth nagar"},
    "dehradun": {"dehradun", "dehradoon"},
    "pauri garhwal": {"pauri garhwal", "garhwal (pauri)"},
    "nainital": {"nainital", "nanital"},
    "udham singh nagar": {"udham singh nagar", "udhamsinghnagar"},
    "cooch behar": {"cooch behar", "coochbehar"},
    "purba medinipur": {"purba medinipur", "medinipur(e)"},
    "south 24 parganas": {"south 24 parganas", "sounth 24 parganas"},
    "kanniyakumari": {"kanniyakumari", "kanyakumari", "nagercoil (kannyiakumari)"},
    "tiruvannamalai": {"tiruvannamalai", "thiruvannamalai"},
    "viluppuram": {"viluppuram", "villupuram"},
    "jagtial": {"jagtial", "jagityal"},
    "mahabubnagar": {"mahabubnagar", "mahbubnagar"},
    "rangareddy": {"rangareddy", "ranga reddy"},
    "bathinda": {"bathinda", "bhatinda"},
    "ferozepur": {"ferozepur", "ferozpur"},
    "fatehgarh sahib": {"fatehgarh sahib", "fatehgarh"},
    "sahibzada ajit singh nagar": {"sahibzada ajit singh nagar", "mohali"},
    "sri muktsar sahib": {"sri muktsar sahib", "muktsar"},
    "tarn taran": {"tarn taran", "tarntaran"},
    "balangir": {"balangir", "bolangir"},
    "kendujhar": {"kendujhar", "keonjhar"},
    "mayurbhanj": {"mayurbhanj", "mayurbhanja"},
    "nabarangpur": {"nabarangpur", "nowarangpur"},
    "sundargarh": {"sundargarh", "sundergarh"},
    "junagadh": {"junagadh", "junagarh"},
    "kutch": {"kutch", "kachchh"},
    "vadodara": {"vadodara", "vadodara(baroda)"},
    "kasaragod": {"kasaragod", "kasargod"},
    "kozhikode": {"kozhikode", "kozhikode(calicut)"},
    "palakkad": {"palakkad", "palakad"},
    "thrissur": {"thrissur", "thirssur"},
    "barwani": {"barwani", "badwani"},
    "budgam": {"budgam", "badgam"},
    "baloda bazar": {"baloda bazar", "balodabazar"},
    "janjgir-champa": {"janjgir-champa", "janjgir"},
    "korea": {"korea", "koria"},
    "east champaran": {"east champaran", "east champaran/ motihari"},
    "sri ganganagar": {"sri ganganagar", "ganganagar"},
    "jhunjhunu": {"jhunjhunu", "jhunjunu"},
    "rajsamand": {"rajsamand", "rajasamand"},
    "south tripura": {"south tripura", "south district"},
}


def normalize_state_name(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    cleaned = re.sub(r"\s+", " ", raw.strip())
    if not cleaned:
        return None
    low = cleaned.lower()
    if low in STATE_CANONICAL_MAP:
        return STATE_CANONICAL_MAP[low]
    return cleaned


def state_match_keys(state: Optional[str]) -> Set[str]:
    if not state:
        return set()
    canon = normalize_state_name(state)
    if not canon:
        return set()
    low = canon.lower()
    keys = {low, state.strip().lower()}
    if low in STATE_RAW_ALIASES:
        keys.update(STATE_RAW_ALIASES[low])
    return keys


def normalize_district_name(raw: Optional[str], state: Optional[str] = None) -> Optional[str]:
    if not raw:
        return None
    cleaned = re.sub(r"\s+", " ", raw.strip())
    cleaned = re.sub(r"\s+(district|dist\.?)$", "", cleaned, flags=re.IGNORECASE).strip()
    if not cleaned:
        return None
    low = cleaned.lower()
    if low in DISTRICT_ALIASES:
        return DISTRICT_ALIASES[low]
    # Check canonical districts in the given state
    canon_state = normalize_state_name(state)
    if canon_state and canon_state in OFFICIAL_DISTRICTS_BY_STATE:
        for d in OFFICIAL_DISTRICTS_BY_STATE[canon_state]:
            if d.lower() == low:
                return d
    return cleaned


def district_match_keys(district: Optional[str], state: Optional[str] = None) -> Set[str]:
    if not district:
        return set()
    canon = normalize_district_name(district, state)
    if not canon:
        return set()
    low = canon.lower()
    keys = {low, district.strip().lower()}
    if low in DISTRICT_QUERY_ALIASES:
        keys.update(DISTRICT_QUERY_ALIASES[low])
    # Also include reverse lookup if raw matches any alias bucket
    for canonical_k, alias_set in DISTRICT_QUERY_ALIASES.items():
        if low in alias_set:
            keys.add(canonical_k)
            keys.update(alias_set)
    return keys


def normalize_taluk_name(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    cleaned = re.sub(r"\s+", " ", raw.strip())
    cleaned = re.sub(r"\s+(taluk|taluka|tahsil|tehsil|mandal|subdivision)$", "", cleaned, flags=re.IGNORECASE).strip()
    return cleaned or None
