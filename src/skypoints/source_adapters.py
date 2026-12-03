from __future__ import annotations

import csv
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .parsing import filename_date


def _as_text(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    value = str(value).strip()
    return value or None


def _date_value(value, source):
    """Normalize a date cell/string to YYYYMMDD; preserve invalid input for validation."""
    if value is None or str(value).strip().upper() in {"", "NULL", "NONE"}:
        return None
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y%m%d")
    raw = str(value).strip()
    # Excel screenshots show US-style M/D/YYYY or MM/DD/YYYY.
    if "/" in raw:
        for fmt in ("%m/%d/%Y", "%m/%d/%y"):
            try:
                return datetime.strptime(raw, fmt).strftime("%Y%m%d")
            except ValueError:
                pass
    # USA file contains unpadded numeric dates such as 6152022 (6/15/2022).
    digits = "".join(ch for ch in raw if ch.isdigit())
    if digits and len(digits) in (7, 8):
        padded = digits.zfill(8)
        try:
            return datetime.strptime(padded, "%m%d%Y").strftime("%Y%m%d")
        except ValueError:
            pass
    # AUS screenshot shows ISO YYYY-MM-DD.
    for fmt in ("%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(raw, fmt).strftime("%Y%m%d")
        except ValueError:
            pass
    return raw


def _canonical(row, country, source_file, row_number, source_file_date):
    country = country.upper()
    if country == "USA":
        mapped = {
            "member_id": row.get("ID"),
            "member_name": row.get("Name"),
            "tier_code": row.get("TierCode"),
            "enrollment_date": _date_value(row.get("Enrollment"), "USA"),
            "last_flight_date": _date_value(row.get("FlightDate"), "USA"),
            "dob": None,
            "member_type": None,
        }
    elif country == "AUS":
        mapped = {
            "member_id": row.get("Unique ID"),
            "member_name": row.get("Member Name"),
            "tier_code": row.get("Tier Type"),
            "enrollment_date": _date_value(row.get("Date of Enrollment"), "AUS"),
            "last_flight_date": _date_value(row.get("Date of Flight"), "AUS"),
            "dob": _date_value(row.get("Date of Birth"), "AUS"),
            "member_type": None,
        }
    elif country == "IND":
        mapped = {
            "member_id": row.get("ID"),
            "member_name": row.get("Name"),
            "tier_code": row.get("TierCode"),
            "enrollment_date": _date_value(row.get("EnrollmentDate"), "IND"),
            "last_flight_date": _date_value(row.get("Flight Date"), "IND"),
            "dob": _date_value(row.get("DOB"), "IND"),
            "member_type": row.get("Individual or Corporate"),
        }
    else:
        raise ValueError(f"Unsupported country adapter: {country}")

    normalized = {k: _as_text(v) for k, v in mapped.items()}
    normalized.update({
        "agent_name": None,
        "state": None,
        "country": country,
        "is_active": "A",  # Country sheets do not provide active status.
        "source_file": source_file,
        "source_line_number": row_number,
        "source_file_date": source_file_date.isoformat(),
        "source_record_number": row_number,
    })
    return normalized


def parse_country_file(path, country):
    """Read country-specific CSV/XLSX schema and map it to canonical member fields."""
    path = Path(path)
    file_date = filename_date(path) or date.fromtimestamp(path.stat().st_mtime)
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            rows = [_canonical(r, country, path.name, i, file_date)
                    for i, r in enumerate(reader, start=2)]
        return rows, []
    if path.suffix.lower() in {".xlsx", ".xlsm"}:
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise RuntimeError("Install openpyxl to read Excel source files") from exc
        workbook = load_workbook(path, read_only=True, data_only=True)
        sheet = workbook.active
        values = sheet.iter_rows(values_only=True)
        headers = [str(v).strip() if v is not None else "" for v in next(values)]
        rows = []
        errors = []
        for row_no, values_row in enumerate(values, start=2):
            if not any(v is not None for v in values_row):
                continue
            source_row = dict(zip(headers, values_row))
            try:
                rows.append(_canonical(source_row, country, path.name, row_no, file_date))
            except Exception as exc:
                errors.append({"source_file": path.name, "line_number": row_no,
                               "reason": str(exc)})
        workbook.close()
        return rows, errors
    raise ValueError(f"Unsupported country file extension: {path.suffix}")
