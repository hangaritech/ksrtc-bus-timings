#!/usr/bin/env python3
"""
Parse all downloaded KSRTC Karnataka bus-station timetable PDFs into structured JSON.
Uses `pdftotext -layout` for text-based PDFs and automatic `pdftoppm` + `tesseract`
OCR fallback for PDFs with corrupted font CMaps.
"""

import concurrent.futures
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from kannada import has_kannada, transliterate_kannada_text
from normalize import (
    COMPILED_SERVICE_PATTERNS,
    classify_service,
    normalize_place,
    normalize_via,
    parse_time_token,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MANIFEST_PATH = DATA_DIR / "manifest.json"
PARSED_PATH = DATA_DIR / "parsed_schedules.json"
REPORT_PATH = DATA_DIR / "parse_report.json"

TIME_TOKEN_RE = re.compile(
    r"(?:(?<!\d)\d{1,2}[:.;]\d{2}(?:\s*(?:AM|PM))?|\b(?:[01]\d|2[0-3])[0-5]\d\b|\b[1-9][0-5]\d\b)",
    re.I,
)

PHONE_RE = re.compile(r"(?:PHONE|PH|CONTACT|TEL|MOB|NO\.?)[^\d]{0,12}(\d{10,12}|\d{3,5}[-\s]\d{6,8})", re.I)
DIVISION_RE = re.compile(r"([A-Z][A-Z\s.]+?DIVISION(?:\s*[:,-]\s*[A-Z\s]+)?)", re.I)


def is_corrupted_text(text: str) -> bool:
    """Detect broken-font-CMap PDFs where pdftotext emits garbage like '00000' or 'SSSSS'."""
    stripped = re.sub(r"\s+", "", text)
    if len(stripped) < 40:
        return True
    upper = text.upper()
    has_keywords = any(
        k in upper for k in ["FROM", "TO", "EXPRESS", "ORDINARY", "VIA", "TIME", "DEP", "SERVICE", "BUS"]
    )
    if has_keywords:
        return False
    # Check unique character diversity
    unique_alpha = set(re.findall(r"[A-Za-z]", stripped))
    return len(unique_alpha) < 8


def extract_text_pdftotext(pdf_path: str) -> str:
    res = subprocess.run(
        ["pdftotext", "-layout", pdf_path, "-"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    return res.stdout or ""


def extract_text_ocr(pdf_path: str, lang: str = "eng", dpi: int = 200, psm: str = "6") -> str:
    """Render PDF pages to PNGs via pdftoppm and OCR with tesseract."""
    with tempfile.TemporaryDirectory() as tmpdir:
        prefix = str(Path(tmpdir) / "page")
        subprocess.run(
            ["pdftoppm", "-png", "-r", str(dpi), pdf_path, prefix],
            capture_output=True,
            timeout=180,
            check=True,
        )
        pages = sorted(Path(tmpdir).glob("page-*.png"))
        texts = []
        for pg in pages:
            cmd = ["tesseract", str(pg), "stdout", "-l", lang, "--psm", psm]
            if psm == "6":
                cmd.extend(["-c", "preserve_interword_spaces=1"])
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=90,
            )
            texts.append(res.stdout or "")
        return "\n\f\n".join(texts)


def extract_header_metadata(lines):
    """Extract division, header title, and contact phone from the top lines."""
    top = "\n".join(lines[:10])
    phone = None
    m_ph = PHONE_RE.search(top)
    if m_ph:
        phone = re.sub(r"\s+", "", m_ph.group(1))
    else:
        # Fallback: any 10-digit mobile number starting with 6-9 in top 6 lines
        m_mob = re.search(r"\b([6-9]\d{9})\b", "\n".join(lines[:6]))
        if m_mob:
            phone = m_mob.group(1)

    division = None
    m_div = DIVISION_RE.search(top)
    if m_div:
        division = re.sub(r"\s+", " ", m_div.group(1)).strip(" :-,")

    header_title = None
    for l in lines[:5]:
        clean = re.sub(r"\s+", " ", l).strip()
        if clean and not re.match(r"^(SL|S\.?NO|FROM|TO|ROUTE|DESTINATION)\b", clean, re.I):
            header_title = clean
            break

    return division, header_title, phone


def detect_layout_order(lines):
    """
    Detect column order from the header lines:
    Returns 'service_before_via' (default) or 'via_before_service'.
    """
    header_window = "\n".join(lines[:20]).upper()
    # Look for a line containing both VIA (or VAI) and SERVICE/CLASS/TYPE
    for l in lines[:20]:
        u = l.upper()
        via_idx = max(u.find("VIA"), u.find("VAI"))
        svc_idx = -1
        for kw in ["SERVICE", "CLASS", "TYPE"]:
            pos = u.find(kw)
            if pos != -1 and (svc_idx == -1 or pos < svc_idx):
                svc_idx = pos
        if via_idx != -1 and svc_idx != -1:
            return "via_before_service" if via_idx < svc_idx else "service_before_via"

    # Also check two consecutive lines combined
    if "VIA" in header_window and "SERVICE" in header_window:
        return "service_before_via"
    return "service_before_via"


def is_service_string(s: str) -> bool:
    if not s or len(s) > 35:
        return False
    for pat, _ in COMPILED_SERVICE_PATTERNS:
        if pat.search(s):
            return True
    return False


def is_header_or_noise_line(line: str) -> bool:
    u = re.sub(r"\s+", " ", line).strip().upper()
    if not u or len(u) < 5:
        return True
    if any(
        u.startswith(p)
        for p in [
            "SL.NO",
            "SL NO",
            "S.NO",
            "S NO",
            "SLNO",
            "KSRTC",
            "K.S.R.T.C",
            "BUS STAND",
            "KEMPEGOWDA",
            "PAGE ",
            "FROM STATION",
            "SOURCE(",
            "ROUTE",
            "DESTINATION",
            "TYPE OF",
            "CLASS OF",
            "DEPARTURE",
            "DEP TIME",
            "VIA PLACES",
            "VAI PLACES",
            "DISTRICT",
        ]
    ):
        return True
    # Header line with FROM and TO and (VIA or SERVICE or TIME)
    if "FROM" in u and "TO" in u and any(k in u for k in ["VIA", "VAI", "SERVICE", "CLASS", "TIME", "DEP", "TYPE"]):
        return True
    return False


def parse_row_tokens(line: str, station_label: str, layout_order: str):
    """
    Parse a single layout-preserved table row into a schedule dict or None.
    """
    if is_header_or_noise_line(line):
        return None

    stripped = line.strip()
    # Split on 2+ spaces, or table border pipes/brackets from OCR
    if "|" in stripped:
        cols = [c.strip(" _|[]") for c in re.split(r"\s*[|\[\]]\s*|\s{2,}", stripped) if c.strip(" _|[]")]
    else:
        cols = [c.strip() for c in re.split(r"\s{2,}", stripped) if c.strip()]
    if len(cols) < 3:
        return None

    # 1. Extract optional leading serial number
    sl_no = None
    if re.match(r"^\d{1,4}[.)]?$", cols[0]):
        sl_no = cols[0].rstrip(".)")
        cols = cols[1:]
    else:
        # Sometimes serial number is glued with single space to From place (e.g., "1 BENGALURU")
        m_lead = re.match(r"^(\d{1,4})[.)]?\s+([A-Za-z].+)$", cols[0])
        if m_lead:
            sl_no = m_lead.group(1)
            cols[0] = m_lead.group(2).strip()

    if len(cols) < 2:
        return None

    # 2. Extract departure time (usually last column, or second-to-last if trailing bus stand column exists)
    dep_time = None
    dep_minutes = None
    time_col_idx = None

    for idx in range(len(cols) - 1, max(-1, len(cols) - 3), -1):
        t_str, t_min = parse_time_token(cols[idx])
        if t_str is not None:
            dep_time, dep_minutes = t_str, t_min
            time_col_idx = idx
            break
        # Sometimes time is glued to the end of the last column with 1 space (e.g. "EXPRESS 17.00")
        m_end = re.search(r"^(.+?)\s+(\d{1,2}[:.;]\d{2}(?:\s*(?:AM|PM))?|\d{3,4})$", cols[idx], re.I)
        if m_end:
            t_str, t_min = parse_time_token(m_end.group(2))
            if t_str is not None:
                dep_time, dep_minutes = t_str, t_min
                cols[idx] = m_end.group(1).strip()
                time_col_idx = None  # already stripped out of cols[idx]
                break

    if dep_time is None:
        return None

    if time_col_idx is not None:
        cols = cols[:time_col_idx]

    if len(cols) < 2:
        return None

    # 3. Assign From, To, Service, Via from remaining columns
    from_place = ""
    to_place = ""
    service_type = ""
    via_places = ""

    if len(cols) == 2:
        # e.g. [FROM, TO] or [TO, SERVICE] — if cols[1] is a service, station is From
        if is_service_string(cols[1]):
            from_place = station_label
            to_place = cols[0]
            service_type = cols[1]
        else:
            from_place = cols[0]
            to_place = cols[1]
    elif len(cols) == 3:
        # Could be [FROM, TO, SERVICE] or [FROM, TO, VIA] or [TO, SERVICE, VIA]
        if is_service_string(cols[2]):
            from_place, to_place, service_type = cols[0], cols[1], cols[2]
        elif is_service_string(cols[1]):
            # Check if cols[0] might be "FROM TO" glued together or just TO
            from_place = station_label
            to_place = cols[0]
            service_type = cols[1]
            via_places = cols[2]
        else:
            from_place, to_place, via_places = cols[0], cols[1], cols[2]
    elif len(cols) == 4:
        from_place, to_place = cols[0], cols[1]
        # Decide which of cols[2], cols[3] is service vs via using semantic check first, then header order
        c2_svc = is_service_string(cols[2])
        c3_svc = is_service_string(cols[3])
        if c2_svc and not c3_svc:
            service_type, via_places = cols[2], cols[3]
        elif c3_svc and not c2_svc:
            via_places, service_type = cols[2], cols[3]
        elif layout_order == "via_before_service":
            via_places, service_type = cols[2], cols[3]
        else:
            service_type, via_places = cols[2], cols[3]
    else:
        # 5+ columns: locate service column by semantic match, join via parts
        svc_idx = None
        for i in range(2, len(cols)):
            if is_service_string(cols[i]):
                svc_idx = i
                break
        from_place = cols[0]
        to_place = cols[1]
        if svc_idx is not None:
            service_type = cols[svc_idx]
            via_parts = [cols[i] for i in range(2, len(cols)) if i != svc_idx]
            via_places = " - ".join(via_parts)
        else:
            if layout_order == "via_before_service":
                via_places = " - ".join(cols[2:-1])
                service_type = cols[-1]
            else:
                service_type = cols[2]
                via_places = " - ".join(cols[3:])

    # Clean up glued service keyword inside to_place (e.g. "DHARMASTALA EXPRESS" when 1 space separated)
    if not service_type and to_place:
        for pat, _ in COMPILED_SERVICE_PATTERNS:
            m = pat.search(to_place)
            if m and m.start() > 2:
                service_type = to_place[m.start():].strip()
                to_place = to_place[:m.start()].strip()
                break

    from_place = re.sub(r"\s+", " ", from_place).strip(" -|,")
    to_place = re.sub(r"\s+", " ", to_place).strip(" -|,")
    via_places = re.sub(r"\s+", " ", via_places).strip(" -|,")
    service_type = re.sub(r"\s+", " ", service_type).strip(" -|,")

    if not from_place or not to_place:
        return None
    # Reject rows where from_place or to_place is purely numeric
    if re.match(r"^\d+$", from_place) or re.match(r"^\d+$", to_place):
        return None

    return {
        "sl_no": sl_no or "",
        "from_place": from_place,
        "from_norm": normalize_place(from_place),
        "to_place": to_place,
        "to_norm": normalize_place(to_place),
        "via_places": via_places,
        "via_norm": normalize_via(via_places),
        "service_type": service_type,
        "service_category": classify_service(service_type) if service_type else "Other",
        "departure_time": dep_time,
        "departure_minutes": dep_minutes,
    }


def parse_nwkrtc_kannada_row(line: str, station_label: str):
    """
    Parse a Kannada OCR row from NWKRTC PDFs like YLP.pdf:
    e.g. '1 ಉ.ಕ ಅಂಕೋಲಾ 51/52 ಯಲ್ಲಾಪುರ ಮಂಗಳೂರು ರಾಜಹಂಸ 6.45'
    """
    stripped = line.strip()
    if not stripped or len(stripped) < 8:
        return None
    # Must end with a departure time token
    m_time = re.search(r"(\d{1,2}[:.;]\d{2})\s*$", stripped)
    if not m_time:
        return None
    dep_time, dep_minutes = parse_time_token(m_time.group(1))
    if dep_time is None:
        return None

    prefix = stripped[: m_time.start()].strip()
    tokens = [t.strip(" |[]().,") for t in re.split(r"\s+", prefix) if t.strip(" |[]().,")]
    if len(tokens) < 3:
        return None

    # Find schedule number token (e.g. 51/52, 100/99, 57, 13, 3/4) — FROM and TO appear right after it!
    sch_idx = None
    for idx in range(1, len(tokens) - 2):
        if re.match(r"^\d{1,4}(?:[/\-\*]\d{1,4})?[A-Za-z]?$", tokens[idx]):
            sch_idx = idx
            break

    if sch_idx is not None and len(tokens) - sch_idx >= 3:
        tail = tokens[sch_idx + 1 :]
    else:
        # Fallback: drop leading serial no if numeric
        tail = tokens[1:] if re.match(r"^\d{1,4}[.)|\]]?$", tokens[0]) else tokens

    if len(tail) < 2:
        return None

    # Check if last token in tail is a service type (e.g. ವೇಗದೂತ, ರಾಜಹಂಸ, EXPRESS)
    service_raw = ""
    last_en = transliterate_kannada_text(tail[-1])
    if is_service_string(last_en):
        service_raw = last_en
        tail = tail[:-1]

    if len(tail) < 2:
        return None

    from_en = transliterate_kannada_text(tail[0])
    to_en = transliterate_kannada_text(tail[1])
    via_en = transliterate_kannada_text(" - ".join(tail[2:])) if len(tail) > 2 else ""

    if not from_en or not to_en or re.match(r"^\d+$", from_en) or re.match(r"^\d+$", to_en):
        return None

    return {
        "sl_no": tokens[0] if re.match(r"^\d{1,4}$", tokens[0]) else "",
        "from_place": from_en,
        "from_norm": normalize_place(from_en),
        "to_place": to_en,
        "to_norm": normalize_place(to_en),
        "via_places": via_en,
        "via_norm": normalize_via(via_en),
        "service_type": service_raw or "Express",
        "service_category": classify_service(service_raw) if service_raw else "Express",
        "departure_time": dep_time,
        "departure_minutes": dep_minutes,
    }


def parse_nwkrtc_english_row(line: str, station_label: str, header_mode: str):
    """
    Parse NWKRTC English table rows across their 3 main layouts:
      - 'time_mid':   SL NO | DEPOT/SCH | TIME | FROM | TO | VIA | [PP NO]
      - 'srs_style':  SL NO | SCH NO | FROM | TO | DEPOT | DIV | SERVICE | TIME
      - 'gjd_style':  SL NO | DIV | DEPOT | SCH NO | SERVICE | FROM | TO | TIME | [PF NO]
    """
    if is_header_or_noise_line(line):
        return None
    stripped = line.strip()
    cols = [c.strip() for c in re.split(r"\s{2,}", stripped) if c.strip()]
    if len(cols) < 4:
        return None

    # Strip leading serial number
    sl_no = ""
    if re.match(r"^\d{1,4}[.)]?$", cols[0]):
        sl_no = cols[0].rstrip(".)")
        cols = cols[1:]
    else:
        m_lead = re.match(r"^(\d{1,4})[.)]?\s+(.+)$", cols[0])
        if m_lead:
            sl_no = m_lead.group(1)
            cols[0] = m_lead.group(2).strip()

    if len(cols) < 3:
        return None

    # Layout 1: TIME appears near the beginning (cols[1] or cols[2]) -> e.g. Gadag PDFs
    if header_mode == "time_mid":
        time_idx = None
        dep_time = dep_minutes = None
        for idx in range(0, min(4, len(cols))):
            t_s, t_m = parse_time_token(cols[idx])
            if t_s is not None:
                time_idx, dep_time, dep_minutes = idx, t_s, t_m
                break
        if time_idx is not None:
            after = cols[time_idx + 1 :]
            # Drop trailing platform number (single digit)
            if after and re.match(r"^\d{1,2}$", after[-1]):
                after = after[:-1]
            # Sometimes DEPOT is right after TIME (e.g. SL | SCH | TIME | DEPOT | FROM | TO | VIA)
            if len(after) >= 4:
                # If after[0] is depot and after[1], after[2] are FROM, TO
                from_p, to_p = after[1], after[2]
                via_p = " - ".join(after[3:])
            elif len(after) == 3:
                from_p, to_p, via_p = after[0], after[1], after[2]
            elif len(after) == 2:
                from_p, to_p, via_p = after[0], after[1], ""
            else:
                return None
            return {
                "sl_no": sl_no,
                "from_place": from_p,
                "from_norm": normalize_place(from_p),
                "to_place": to_p,
                "to_norm": normalize_place(to_p),
                "via_places": via_p,
                "via_norm": normalize_via(via_p),
                "service_type": "Express",
                "service_category": "Express",
                "departure_time": dep_time,
                "departure_minutes": dep_minutes,
            }

    # Layout 2: SRS.pdf style: SCH NO | FROM | TO | DEPOT | DIV | SERVICE | TIME
    if header_mode == "srs_style":
        dep_time, dep_minutes = parse_time_token(cols[-1])
        if dep_time is None:
            return None
        body = cols[:-1]
        # Sometimes SCH NO and FROM are single-space glued (e.g., "18/19 MNG")
        if body and re.match(r"^\d+(?:[/\-\*]\d+)*\s+[A-Za-z]", body[0]):
            parts = body[0].split(None, 1)
            body = [parts[0], parts[1]] + body[1:]
        # Drop leading schedule number
        if body and re.match(r"^\d[\d/\-\*A-Za-z]*$", body[0]):
            body = body[1:]
        if len(body) < 3:
            return None
        svc = body[-1] if is_service_string(body[-1]) else ""
        from_p, to_p = body[0], body[1]
        if not from_p or not to_p or re.match(r"^\d+$", from_p) or re.match(r"^\d+$", to_p):
            return None
        return {
            "sl_no": sl_no,
            "from_place": from_p,
            "from_norm": normalize_place(from_p),
            "to_place": to_p,
            "to_norm": normalize_place(to_p),
            "via_places": "",
            "via_norm": "",
            "service_type": svc or "Express",
            "service_category": classify_service(svc) if svc else "Express",
            "departure_time": dep_time,
            "departure_minutes": dep_minutes,
        }

    # Layout 3: GJD style: DIV | DEPOT | SCH NO | SERVICE | FROM | TO | DEP TIME | [PF NO]
    if header_mode == "gjd_style":
        # Strip optional trailing platform no
        if cols and re.match(r"^\d{1,2}$", cols[-1]):
            cols = cols[:-1]
        dep_time, dep_minutes = parse_time_token(cols[-1])
        if dep_time is None or len(cols) < 4:
            return None
        body = cols[:-1]
        # Find service column
        svc_idx = None
        for i, c in enumerate(body):
            if is_service_string(c):
                svc_idx = i
                break
        if svc_idx is not None and len(body) - svc_idx >= 3:
            svc = body[svc_idx]
            from_p, to_p = body[svc_idx + 1], body[svc_idx + 2]
            via_p = " - ".join(body[svc_idx + 3 :])
            return {
                "sl_no": sl_no,
                "from_place": from_p,
                "from_norm": normalize_place(from_p),
                "to_place": to_p,
                "to_norm": normalize_place(to_p),
                "via_places": via_p,
                "via_norm": normalize_via(via_p),
                "service_type": svc,
                "service_category": classify_service(svc),
                "departure_time": dep_time,
                "departure_minutes": dep_minutes,
            }

    return None


def detect_nwkrtc_mode(lines):
    top = "\n".join(lines[:20]).upper()
    for l in lines[:20]:
        u = l.upper()
        if "TIME" in u and "FROM" in u and u.find("TIME") < u.find("FROM"):
            return "time_mid"
        if "TYPE OF SER" in u and "FROM" in u and u.find("TYPE OF SER") < u.find("FROM"):
            return "gjd_style"
    if "PÀæ.¸ÀA" in "\n".join(lines[:10]) or "WÀlPÀ" in "\n".join(lines[:10]):
        return "srs_style"
    return "standard"


def parse_single_pdf(entry):
    corp = entry.get("corporation", "KSRTC")
    label = entry["label"]
    url = entry["url"]
    filename = entry["filename"]
    local_path = entry["local_path"]

    station_base = {
        "corporation": corp,
        "name": label,
        "normalized_name": normalize_place(label),
        "header_title": None,
        "division": None,
        "contact_phone": None,
        "pdf_url": url,
        "pdf_filename": filename,
        "parse_status": "failed",
        "parse_method": "none",
        "row_count": 0,
        "error": None,
    }

    if entry["status"] == "failed" or not Path(local_path).exists():
        station_base["error"] = entry.get("error") or "PDF download failed"
        return station_base, []

    try:
        text = extract_text_pdftotext(local_path)
        method = "pdftotext"
        use_kannada_ocr = False

        if corp == "NWKRTC":
            kan_chars = len(re.findall(r"[\u0C80-\u0CFF]", text))
            eng_words = len(
                re.findall(
                    r"\b(?:EXPRESS|ORDINARY|RAJAHAMSA|SLEEPER|VOLVO|HUBBALLI|HUBLI|BELAGAVI|BELGAUM|DHARWAD|BANGALORE|BENGALURU|SIRSI|YELLAPUR|GADAG|BAGALKOT|HAVERI|KARWAR|KUMTA|FROM|TO)\b",
                    text,
                    re.I,
                )
            )
            if eng_words < 5 and (kan_chars >= 20 or is_corrupted_text(text)):
                text = extract_text_ocr(local_path, lang="kan", dpi=300, psm="4")
                method = "ocr_kan"
                use_kannada_ocr = True
        elif is_corrupted_text(text):
            text = extract_text_ocr(local_path, lang="eng", dpi=200, psm="6")
            method = "ocr"

        lines = [l for l in text.splitlines() if l.strip()]
        if not lines:
            station_base["error"] = "No text extracted"
            return station_base, []

        division, header_title, phone = extract_header_metadata(lines)
        layout_order = detect_layout_order(lines)
        nwk_mode = detect_nwkrtc_mode(lines) if corp == "NWKRTC" and not use_kannada_ocr else "standard"

        rows = []
        for line in lines:
            parsed = None
            if use_kannada_ocr:
                parsed = parse_nwkrtc_kannada_row(line, label)
            elif corp == "NWKRTC" and nwk_mode != "standard":
                parsed = parse_nwkrtc_english_row(line, label, nwk_mode)
                if not parsed:
                    parsed = parse_row_tokens(line, label, layout_order)
            else:
                parsed = parse_row_tokens(line, label, layout_order)
            if parsed:
                rows.append(parsed)

        station_base["header_title"] = header_title
        station_base["division"] = division
        station_base["contact_phone"] = phone
        station_base["parse_method"] = method
        station_base["row_count"] = len(rows)
        station_base["parse_status"] = "ok" if len(rows) > 0 else "empty"
        return station_base, rows
    except Exception as e:
        station_base["error"] = str(e)
        return station_base, []


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    files = manifest["files"]
    print(f"Parsing {len(files)} KSRTC station PDFs (with automatic OCR fallback for corrupted fonts)...")

    stations = []
    all_schedules = []

    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        for i, (station, rows) in enumerate(pool.map(parse_single_pdf, files), start=1):
            stations.append(station)
            for r in rows:
                r["corporation"] = station["corporation"]
                r["bus_station"] = station["name"]
                r["bus_station_norm"] = station["normalized_name"]
                r["pdf_filename"] = station["pdf_filename"]
                all_schedules.append(r)
            if station["parse_method"] == "ocr" or station["parse_status"] != "ok" or i % 25 == 0 or i == len(files):
                print(
                    f"  [{i:3d}/{len(files)}] {station['name']:32s} | "
                    f"status={station['parse_status']:6s} | method={station['parse_method']:9s} | rows={station['row_count']}"
                )

    parsed_payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stations": stations,
        "schedules": all_schedules,
    }
    PARSED_PATH.write_text(json.dumps(parsed_payload, ensure_ascii=False), encoding="utf-8")

    ok_stations = [s for s in stations if s["parse_status"] == "ok"]
    ocr_stations = [s for s in stations if s["parse_method"] == "ocr"]
    empty_or_failed = [s for s in stations if s["parse_status"] != "ok"]

    report = {
        "generated_at": parsed_payload["generated_at"],
        "total_stations": len(stations),
        "parsed_ok": len(ok_stations),
        "ocr_used": len(ocr_stations),
        "empty_or_failed": len(empty_or_failed),
        "total_schedules": len(all_schedules),
        "problem_stations": [
            {"name": s["name"], "status": s["parse_status"], "method": s["parse_method"], "error": s["error"]}
            for s in empty_or_failed
        ],
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("\n=== PARSE SUMMARY ===")
    print(f"Stations parsed OK : {report['parsed_ok']}/{report['total_stations']} (OCR used on {report['ocr_used']})")
    print(f"Total bus schedules: {report['total_schedules']}")
    print(f"Empty/failed       : {report['empty_or_failed']}")
    print(f"Report saved to    : {REPORT_PATH}")


if __name__ == "__main__":
    main()
