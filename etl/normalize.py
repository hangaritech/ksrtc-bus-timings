"""
Shared normalization utilities for KSRTC Karnataka place names,
service types (bus names), and departure times.
"""

import re

# Canonical Karnataka & neighboring state city/town aliases
PLACE_ALIASES = {
    "BANGALORE": "BENGALURU",
    "BANGLORE": "BENGALURU",
    "BANGAIORE": "BENGALURU",
    "BANGLOUR": "BENGALURU",
    "BANGAGALORE": "BENGALURU",
    "BANGALURU": "BENGALURU",
    "BENGALORE": "BENGALURU",
    "BENGALURU KBS": "BENGALURU",
    "BENGALURU MRBS": "BENGALURU",
    "BENGALURU MYSORE ROAD": "BENGALURU",
    "KEMPEGOWDA BUS STAND": "BENGALURU",
    "MAJESTIC": "BENGALURU",
    "MYSORE": "MYSURU",
    "MYSORE RURAL": "MYSURU",
    "MANGALORE": "MANGALURU",
    "MANGALURU": "MANGALURU",
    "TUMKUR": "TUMAKURU",
    "TUMAKUR": "TUMAKURU",
    "HUBLI": "HUBBALLI",
    "HUBBALLI": "HUBBALLI",
    "BELGAUM": "BELAGAVI",
    "SHIMOGA": "SHIVAMOGGA",
    "SHIMOGGA": "SHIVAMOGGA",
    "SHIVAMOGA": "SHIVAMOGGA",
    "SHIVAMOGG": "SHIVAMOGGA",
    "SHIVMOGGA": "SHIVAMOGGA",
    "SHIMOA": "SHIVAMOGGA",
    "YELLAPUR": "YELLAPURA",
    "YELLAPURA": "YELLAPURA",
    "YALLAPUR": "YELLAPURA",
    "YALLAPURA": "YELLAPURA",
    "YALLPURA": "YELLAPURA",
    "YALLPUR": "YELLAPURA",
    "YLP": "YELLAPURA",
    "SRS": "SIRSI",
    "BNG": "BENGALURU",
    "BLR": "BENGALURU",
    "MNG": "MANGALURU",
    "MYSOUR": "MYSURU",
    "MYS": "MYSURU",
    "KMT": "KUMTA",
    "DND": "DANDELI",
    "DANDALI": "DANDELI",
    "HBL": "HUBBALLI",
    "DWR": "DHARWAD",
    "DWD": "DHARWAD",
    "BGM": "BELAGAVI",
    "BELGAM": "BELAGAVI",
    "KWR": "KARWAR",
    "BTL": "BHATKAL",
    "ANK": "ANKOLA",
    "HYL": "HALIYAL",
    "GDG": "GADAGA",
    "GJD": "GAJENDRAGAD",
    "HNG": "HUNGUND",
    "KST": "KUSHTAGI",
    "BGK": "BAGALKOT",
    "VJP": "VIJAYAPURA",
    "HVR": "HAVERI",
    "RNB": "RANEBENNURU",
    "CKD": "CHIKKODI",
    "ATN": "ATHANI",
    "KOLLAPUR": "KOLHAPUR",
    "BAGALKOTE": "BAGALKOT",
    "HUBBALLI NEW": "HUBBALLI",
    "DHARWAD NEW": "DHARWAD",
    "DHARWAD OLD": "DHARWAD",
    "BELAGAVI CBS": "BELAGAVI",
    "BELAGAVI CBT": "BELAGAVI",
    "GULBARGA": "KALABURAGI",
    "KALBURGI": "KALABURAGI",
    "BELLARY": "BALLARI",
    "BIJAPUR": "VIJAYAPURA",
    "VIJAYAPUR": "VIJAYAPURA",
    "HOSPET": "HOSAPETE",
    "CHIKMAGALUR": "CHIKKAMAGALURU",
    "CHIKKAMAGALUR": "CHIKKAMAGALURU",
    "CHIKBALLAPUR": "CHIKKABALLAPURA",
    "CHICKBALLAPUR": "CHIKKABALLAPURA",
    "CHIKKABALLAPUR": "CHIKKABALLAPURA",
    "CHICKBALLAPURA": "CHIKKABALLAPURA",
    "DHARMASTALA": "DHARMASTHALA",
    "DHARMSTHALA": "DHARMASTHALA",
    "DHARMASTHALA NEW BUS STAND": "DHARMASTHALA",
    "KOLARA": "KOLAR",
    "CHANRAYPATTANA": "CHANNARAYAPATNA",
    "CHANNARAYAPATTANA": "CHANNARAYAPATNA",
    "C R PATNA": "CHANNARAYAPATNA",
    "CR PATNA": "CHANNARAYAPATNA",
    "SAKLESHPURA": "SAKALESHPURA",
    "SAKALESHPUR": "SAKALESHPURA",
    "SAKLESHPUR": "SAKALESHPURA",
    "ARSIKERE": "ARASIKERE",
    "CHAMARAJNAGAR": "CHAMARAJANAGARA",
    "CHAMRAJNAGAR": "CHAMARAJANAGARA",
    "CHAMARAJANAGAR": "CHAMARAJANAGARA",
    "GOWRIBIDNUR": "GOWRIBIDANUR",
    "GAURIBIDANUR": "GOWRIBIDANUR",
    "DODDABALLAPUR": "DODDABALLAPURA",
    "CHINTHAMANI": "CHINTAMANI",
    "CHANNAPATNA": "CHANNAPATTANA",
    "GUNDLUPET": "GUNDLUPETE",
    "NANJANGUD": "NANJANGUDU",
    "KUNDAPUR": "KUNDAPURA",
    "PUTTUR": "PUTTURU",
    "SULLIA": "SULLYA",
    "SUBRAHMANYA": "KUKKE SUBRAHMANYA",
    "KUKKESUBRAHMANYA": "KUKKE SUBRAHMANYA",
    "DAVANGERE": "DAVANAGERE",
    "DAVANAGAERE": "DAVANAGERE",
    "CHITRADURG": "CHITRADURGA",
    "HOLENARSIPURA": "HOLENARASIPURA",
    "HOLENARASIPUR": "HOLENARASIPURA",
    "ARKALGUD": "ARAKALAGUDU",
    "ARAKALAGUD": "ARAKALAGUDU",
    "SOMWARPET": "SOMAVARAPETE",
    "SOMVARAPETE": "SOMAVARAPETE",
    "MADIKERI": "MADIKERI",
    "MERCARA": "MADIKERI",
    "CALICUT": "KOZHIKODE",
    "CACILUT": "KOZHIKODE",
    "CANNANORE": "KANNUR",
    "TRIVANDRUM": "THIRUVANANTHAPURAM",
    "TRICHUR": "THRISSUR",
    "COCHIN": "ERNAKULAM",
    "POONA": "PUNE",
    "BOMBAY": "MUMBAI",
    "MADRAS": "CHENNAI",
    "HYDRABAD": "HYDERABAD",
    "TIRUPATHI": "TIRUPATI",
    "SHIDALAGHATA": "SIDLAGHATTA",
    "SHIDLAGHATTA": "SIDLAGHATTA",
    "RAMANAGAR": "RAMANAGARA",
    "KANAKAPUR": "KANAKAPURA",
    "PANDAVAPUR": "PANDAVAPURA",
    "SRIRANGAPATNA": "SRIRANGAPATTANA",
    "MANDYA": "MANDYA",
    "K R NAGAR": "KR NAGARA",
    "K.R.NAGAR": "KR NAGARA",
    "K R PET": "KR PETE",
    "K.R.PET": "KR PETE",
    "H D KOTE": "HD KOTE",
    "H.D.KOTE": "HD KOTE",
    "T NARASIPURA": "T NARASIPURA",
    "T.NARASIPURA": "T NARASIPURA",
    "B C ROAD": "BC ROAD",
    "B.C.ROAD": "BC ROAD",
    "ALUR": "ALURU",
    "BELURU": "BELUR",
    "BANAVARA": "BANAWARA",
    "BANGARPET": "BANGARPETE",
    "MULBAGAL": "MULABAGILU",
    "MULBAGALU": "MULABAGILU",
    "SRINIVASAPUR": "SRINIVASAPURA",
    "MALUR": "MALURU",
    "SHIKARIPUR": "SHIKARIPURA",
    "SAGAR": "SAGARA",
    "BHADRAVATI": "BHADRAVATHI",
    "HARIHAR": "HARIHARA",
    "RANEBENNUR": "RANEBENNURU",
    "HAVERI": "HAVERI",
    "GADAG": "GADAGA",
    "KOPPAL": "KOPPALA",
    "RAICHUR": "RAICHURU",
    "YADGIR": "YADAGIRI",
    "BIDAR": "BIDAR",
}

# Known KSRTC service types / bus names for classification and extraction
SERVICE_PATTERNS = [
    (r"AMBAARI\s*DREAM\s*CLASS|AMBARI\s*DREAM", "Ambaari Dream Class"),
    (r"AMBAARI\s*UTSAV|AMBARI\s*UTSAV", "Ambaari Utsav"),
    (r"AMBAARI|AMBARI", "Ambaari"),
    (r"AIRAVAT\s*CLUB\s*CLASS|AIRAVATH\s*CLUB", "Airavat Club Class"),
    (r"AIRAVAT\s*DIAMOND", "Airavat Diamond Class"),
    (r"AIRAVAT|AIRAVATH", "Airavat"),
    (r"FLY\s*BUS|FLYBUS", "Flybus"),
    (r"EV\s*POWER\s*PLUS|ELECTRIC|E-?BUS", "EV Power Plus"),
    (r"ASHWAMEDHA", "Ashwamedha"),
    (r"PALLAKKI|PALAKKI", "Pallakki"),
    (r"RAJAHAMSA|RAJAHMSA|RAJHANSA|RAJA\s*HAMSA|\bR\s*/\s*H\b|\bR\s+H\b", "Rajahamsa"),
    (r"VOLVO|MULTI\s*AXLE|SCANIA|MERCEDES", "Volvo / Multi-Axle"),
    (r"A/?C\s*SLEEPER|AC\s*SLEEPER|AC\s*SLP", "A/C Sleeper"),
    (r"NON[\s-]*A/?C\s*SLEEPER|NAC\s*SLEEPER|N/?A/?C\s*SLEEPER|NON\s*AC\s*SLP|N\s*A\s*C\s*SLEEPER|^NON\s*A/?C$", "Non-A/C Sleeper"),
    (r"SEMI[\s-]*SLEEPER", "Semi-Sleeper"),
    (r"SLEEPER|SLP\b", "Sleeper"),
    (r"VAIBHAV", "Karnataka Vaibhav"),
    (r"KARNATAKA\s*SARIGE|SARIGE|KARSAR|\bK\s*/\s*S\b|K\.?S\.?R\.?T\.?C", "Karnataka Sarige"),
    (r"NON[\s-]*STOP|DIRECT|LIMITED\s*STOP|\bLIMITED\b", "Non-Stop"),
    (r"EXPRESS|EXP\b|EXPRES", "Express"),
    (r"ORDINARY|ORDINERY|ORD\b|ORIDINARY|ORDNARY|LOCAL|PASSENGER|SHUTTLE", "Ordinary"),
    (r"CITY|SUBURBAN|URBAN|NGR|NAGAR|J-?NARM|JNNURM", "City / Suburban"),
    (r"DELUXE|LUXURY|SUPER\s*LUXURY|CORONA|MINI", "Deluxe / Luxury"),
]

COMPILED_SERVICE_PATTERNS = [(re.compile(p, re.I), cat) for p, cat in SERVICE_PATTERNS]


def normalize_place(raw: str) -> str:
    if not raw:
        return ""
    s = raw.upper().strip()
    # Remove trailing depot numbers like "BANGALORE-5", "HASSAN -2", "MYSURU-1"
    s = re.sub(r"\s*-\s*\d+\s*$", "", s)
    # Remove "BUS STAND", "BUS STATION", "BS" suffixes for matching
    s = re.sub(r"\b(NEW\s+)?BUS\s*(STAND|STATION)\b", "", s)
    s = re.sub(r"\bBS\b$", "", s)
    # Normalize punctuation and spaces
    s = re.sub(r"[.,;:()/_]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return PLACE_ALIASES.get(s, s)


def normalize_via(raw: str) -> str:
    if not raw:
        return ""
    # Split on -, comma, /, or multiple spaces
    parts = re.split(r"[-,/]+", raw)
    norm_parts = []
    for p in parts:
        p_clean = p.strip()
        if not p_clean:
            continue
        np = normalize_place(p_clean)
        if np:
            norm_parts.append(np)
    return " | ".join(norm_parts)


def classify_service(raw: str) -> str:
    if not raw:
        return "Other"
    s = raw.strip()
    for pat, category in COMPILED_SERVICE_PATTERNS:
        if pat.search(s):
            return category
    return "Other"


def parse_time_token(raw: str):
    """
    Parse diverse KSRTC time formats into (HH:MM, minutes_since_midnight).
    Supports: 17.00, 8.45, 20:00, 2:00, 0230, 445, 600, 1430, 06.30 AM, 24.00 -> 00:00.
    Returns (None, None) if not a valid time.
    """
    if not raw:
        return None, None
    s = raw.strip().strip("_|[]()").strip().upper()
    # Strip trailing notes like "(DAILY)", "*", "HRS"
    s = re.sub(r"\s*(HRS?|IST|\*)$", "", s).strip()

    ampm = None
    m_ap = re.search(r"\b(AM|PM)\b", s)
    if m_ap:
        ampm = m_ap.group(1)
        s = re.sub(r"\b(AM|PM)\b", "", s).strip()

    # Format 1: HH:MM or H:MM or HH.MM or H.MM or HH;MM
    m = re.match(r"^(\d{1,2})[:.;,](\d{2})$", s)
    if m:
        hh, mm = int(m.group(1)), int(m.group(2))
    else:
        # Format 2: 3 or 4 digit military time (e.g., 445 -> 04:45, 0230 -> 02:30, 1430 -> 14:30)
        m2 = re.match(r"^(\d{3,4})$", s)
        if not m2:
            return None, None
        digits = m2.group(1)
        if len(digits) == 3:
            hh, mm = int(digits[0]), int(digits[1:])
        else:
            hh, mm = int(digits[:2]), int(digits[2:])

    if ampm == "PM" and 1 <= hh <= 11:
        hh += 12
    elif ampm == "AM" and hh == 12:
        hh = 0

    if hh == 24 and mm == 0:
        hh = 0

    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        return None, None

    return f"{hh:02d}:{mm:02d}", hh * 60 + mm
