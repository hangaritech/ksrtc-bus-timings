"""
Kannada Unicode to English transliteration & Karnataka place/service dictionary
for NWKRTC Kannada timetable PDFs (e.g., YLP.pdf, Chikkodi, Kumta, etc.).
"""

import re

KANNADA_SERVICES = {
    "ವೇಗದೂತ": "Express",
    "ವೇಗದೂತ/ಸಾಮಾನ್ಯ": "Express",
    "ರಾಜಹಂಸ": "Rajahamsa",
    "ರಾಜಹ೦ಸ": "Rajahamsa",
    "ಸಾಮಾನ್ಯ": "Ordinary",
    "ಸಾದಾ": "Ordinary",
    "ಐರಾವತ": "Airavat",
    "ಅಂಬಾರಿ": "Ambaari",
    "ಪಲ್ಲಕ್ಕಿ": "Pallakki",
    "ಸ್ಲೀಪರ್": "Sleeper",
    "ಶಯನ": "Sleeper",
    "ವೋಲ್ವೋ": "Volvo / Multi-Axle",
    "ನಗರ": "City / Suburban",
    "ತಡೆರಹಿತ": "Non-Stop",
    "ನಾನ್ ಸ್ಟಾಪ್": "Non-Stop",
    "ಸಾರಿಗೆ": "Karnataka Sarige",
}

KANNADA_PLACES = {
    "ಯಲ್ಲಾಪುರ": "Yellapura",
    "ಶಿವಮೊಗ್ಗ": "Shivamogga",
    "ಶಿರಸಿ": "Sirsi",
    "ಸಿರಸಿ": "Sirsi",
    "ಹುಬ್ಬಳ್ಳಿ": "Hubballi",
    "ಧಾರವಾಡ": "Dharwad",
    "ಬೆಂಗಳೂರು": "Bengaluru",
    "ಮೈಸೂರು": "Mysuru",
    "ಮಂಗಳೂರು": "Mangaluru",
    "ಕಾರವಾರ": "Karwar",
    "ಅಂಕೋಲಾ": "Ankola",
    "ಅ೦ಕೋಲಾ": "Ankola",
    "ಕುಮಟಾ": "Kumta",
    "ಭಟ್ಕಳ": "Bhatkal",
    "ಹೊನ್ನಾವರ": "Honnavara",
    "ಗೋಕರ್ಣ": "Gokarna",
    "ದಾಂಡೇಲಿ": "Dandeli",
    "ಹಳಿಯಾಳ": "Haliyal",
    "ಮುಂಡಗೋಡ": "Mundgod",
    "ಸಿದ್ದಾಪುರ": "Siddapura",
    "ಸಾಗರ": "Sagara",
    "ಧರ್ಮಸ್ಥಳ": "Dharmasthala",
    "ಉಡುಪಿ": "Udupi",
    "ಕುಂದಾಪುರ": "Kundapura",
    "ಬೆಳಗಾವಿ": "Belagavi",
    "ಚಿಕ್ಕೋಡಿ": "Chikkodi",
    "ಅಥಣಿ": "Athani",
    "ಗೋಕಾಕ": "Gokak",
    "ನಿಪ್ಪಾಣಿ": "Nippani",
    "ಸಂಕೇಶ್ವರ": "Sankeshwar",
    "ಬಾಗಲಕೋಟ": "Bagalkot",
    "ಬಾಗಲಕೋಟೆ": "Bagalkot",
    "ವಿಜಯಪುರ": "Vijayapura",
    "ಗದಗ": "Gadaga",
    "ಹಾವೇರಿ": "Haveri",
    "ರಾಣೆಬೆನ್ನೂರು": "Ranebennuru",
    "ರಾಣೇಬೆನ್ನೂರು": "Ranebennuru",
    "ದಾವಣಗೆರೆ": "Davanagere",
    "ಚಿತ್ರದುರ್ಗ": "Chitradurga",
    "ತುಮಕೂರು": "Tumakuru",
    "ಹಾಸನ": "Hassan",
    "ಚಿಕ್ಕಮಗಳೂರು": "Chikkamagaluru",
    "ಮಡಿಕೇರಿ": "Madikeri",
    "ರಾಯಚೂರು": "Raichuru",
    "ಲಿಂಗಸಗೂರು": "Lingsugur",
    "ಬಳ್ಳಾರಿ": "Ballari",
    "ಹೊಸಪೇಟೆ": "Hosapete",
    "ಕೊಪ್ಪಳ": "Koppala",
    "ಕಲಬುರಗಿ": "Kalaburagi",
    "ಬೀದರ್": "Bidar",
    "ಯಾದಗಿರಿ": "Yadagiri",
    "ಕಲಘಟಗಿ": "Kalghatgi",
    "ಕೊಲ್ಲಾಪುರ": "Kolhapur",
    "ಪುಣೆ": "Pune",
    "ಮುಂಬೈ": "Mumbai",
    "ಪಣಜಿ": "Panaji",
    "ಗೋವಾ": "Goa",
    "ಮಂತ್ರಾಲಯ": "Mantralaya",
    "ತಿರುಪತಿ": "Tirupati",
    "ಹೈದರಾಬಾದ್": "Hyderabad",
    "ಜಮಖಂಡಿ": "Jamakhandi",
    "ಮುಧೋಳ": "Mudhol",
    "ಬಾದಾಮಿ": "Badami",
    "ಇಳಕಲ್": "Ilkal",
    "ಹುನಗುಂದ": "Hungund",
    "ಸವದತ್ತಿ": "Savadatti",
    "ರಾಮದುರ್ಗ": "Ramadurga",
    "ಬೈಲಹೊಂಗಲ": "Bailhongal",
    "ಖಾನಾಪುರ": "Khanapur",
    "ಲೋಂಡಾ": "Londa",
    "ಜೋಯಿಡಾ": "Joida",
    "ಅಳ್ನಾವರ": "Alnavar",
    "ಬ್ಯಾಡಗಿ": "Byadagi",
    "ಹಾನಗಲ್": "Hanagal",
    "ಹಿರೇಕೆರೂರು": "Hirekerur",
    "ಸವಣೂರು": "Savanur",
    "ಶಿಗ್ಗಾಂವ": "Shiggaon",
    "ಶಿಗ್ಗಾವಿ": "Shiggaon",
    "ಶಿಕಾರಿಪುರ": "Shikaripura",
    "ಸೊರಬ": "Soraba",
    "ತೀರ್ಥಹಳ್ಳಿ": "Thirthahalli",
    "ಭದ್ರಾವತಿ": "Bhadravathi",
    "ಕಡೂರು": "Kaduru",
    "ಅರಸೀಕೆರೆ": "Arasikere",
}

# Pure-Python Kannada Unicode phonetic transliteration table
VOWELS = {
    "ಅ": "a", "ಆ": "aa", "ಇ": "i", "ಈ": "ee", "ಉ": "u", "ಊ": "oo",
    "ಋ": "ru", "ಎ": "e", "ಏ": "e", "ಐ": "ai", "ಒ": "o", "ಓ": "o", "ಔ": "au",
}

MATRAS = {
    "ಾ": "a", "ಿ": "i", "ೀ": "ee", "ು": "u", "ೂ": "oo",
    "ೃ": "ru", "ೆ": "e", "ೇ": "e", "ೈ": "ai", "ೊ": "o", "ೋ": "o", "ೌ": "au",
}

CONSONANTS = {
    "ಕ": "k", "ಖ": "kh", "ಗ": "g", "ಘ": "gh", "ಙ": "ng",
    "ಚ": "ch", "ಛ": "chh", "ಜ": "j", "ಝ": "jh", "ಞ": "ny",
    "ಟ": "t", "ಠ": "th", "ಡ": "d", "ಢ": "dh", "ಣ": "n",
    "ತ": "t", "ಥ": "th", "ದ": "d", "ಧ": "dh", "ನ": "n",
    "ಪ": "p", "ಫ": "ph", "ಬ": "b", "ಭ": "bh", "ಮ": "m",
    "ಯ": "y", "ರ": "r", "ಱ": "r", "ಲ": "l", "ವ": "v",
    "ಶ": "sh", "ಷ": "sh", "ಸ": "s", "ಹ": "h", "ಳ": "l",
}

HALANT = "್"
ANUSVARA = {"ಂ", "೦"}  # OCR sometimes reads anusvara as Kannada digit 0
VISARGA = "ಃ"
KN_DIGITS = str.maketrans("೦೧೨೩೪೫೬೭೮೯", "0123456789")


def has_kannada(text: str) -> bool:
    return bool(re.search(r"[\u0C80-\u0CFF]", text or ""))


def transliterate_kannada_word(word: str) -> str:
    w = word.strip().strip(".,|[]()-")
    if not w:
        return ""
    # Normalize OCR anusvara confusion (೦ inside word)
    w_norm = re.sub(r"(?<=[\u0C80-\u0CFF])೦(?=[\u0C80-\u0CFF])", "ಂ", w)
    if w_norm in KANNADA_PLACES:
        return KANNADA_PLACES[w_norm]
    if w_norm in KANNADA_SERVICES:
        return KANNADA_SERVICES[w_norm]
    # Check partial prefix/match for common OCR truncations
    for kn, en in KANNADA_PLACES.items():
        if w_norm == kn or (len(kn) >= 5 and w_norm.startswith(kn)):
            return en

    out = []
    i = 0
    n = len(w_norm)
    while i < n:
        ch = w_norm[i]
        if ch in VOWELS:
            out.append(VOWELS[ch])
            i += 1
        elif ch in CONSONANTS:
            base = CONSONANTS[ch]
            if i + 1 < n and w_norm[i + 1] == HALANT:
                out.append(base)
                i += 2
            elif i + 1 < n and w_norm[i + 1] in MATRAS:
                out.append(base + MATRAS[w_norm[i + 1]])
                i += 2
            else:
                # Inherent 'a' (omit trailing 'a' on final consonant? Keep for Karnataka place names like Yellapura)
                out.append(base + "a")
                i += 1
        elif ch in ANUSVARA:
            out.append("n")
            i += 1
        elif ch == VISARGA:
            out.append("h")
            i += 1
        elif ch in MATRAS:
            out.append(MATRAS[ch])
            i += 1
        else:
            out.append(ch.translate(KN_DIGITS))
            i += 1
    res = "".join(out)
    return res.title() if res else word


def transliterate_kannada_text(text: str) -> str:
    if not text or not has_kannada(text):
        return text
    # First check whole phrase in dictionary
    clean = text.strip()
    if clean in KANNADA_SERVICES:
        return KANNADA_SERVICES[clean]
    if clean in KANNADA_PLACES:
        return KANNADA_PLACES[clean]

    parts = re.split(r"(\s+|[-,/]+)", clean)
    out = []
    for p in parts:
        if has_kannada(p):
            out.append(transliterate_kannada_word(p))
        else:
            out.append(p)
    return "".join(out).strip()
