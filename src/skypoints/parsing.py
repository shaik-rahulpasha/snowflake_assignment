import csv
import json
import re
from datetime import date, datetime
from pathlib import Path
from .config import MEMBER_FIELDS


def filename_date(path: Path) -> date | None:
    match = re.search(r"(?<!\d)(20\d{6})(?!\d)", path.name)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), "%Y%m%d").date()
    except ValueError:
        return None


def parse_member_file(path):
    path = Path(path)
    file_date = filename_date(path) or date.fromtimestamp(path.stat().st_mtime)
    rows, errors = [], []
    header_seen = False
    record_number = 0
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for line_no, line in enumerate(handle, 1):
            line = line.rstrip("\r\n")
            if not line.strip():
                continue
            parts = next(csv.reader([line], delimiter="|", quotechar='"'))
            if parts and parts[0] == "":
                parts = parts[1:]
            kind = parts[0].strip().upper() if parts else ""
            if kind == "H":
                header_seen = True
                continue
            if kind != "D":
                errors.append({"source_file": path.name, "line_number": line_no,
                               "reason": f"Unsupported record type: {kind}", "raw_record": line})
                continue
            if not header_seen:
                errors.append({"source_file": path.name, "line_number": line_no,
                               "reason": "Detail record before header", "raw_record": line})
                continue
            values = parts[1:]
            if len(values) != len(MEMBER_FIELDS):
                errors.append({"source_file": path.name, "line_number": line_no,
                               "reason": f"Expected {len(MEMBER_FIELDS)} detail fields; got {len(values)}",
                               "raw_record": line})
                continue
            record_number += 1
            row = {key: (value.strip() or None) for key, value in zip(MEMBER_FIELDS, values)}
            row.update(source_file=path.name, source_line_number=line_no,
                       source_file_date=file_date.isoformat(),
                       source_record_number=record_number, raw_record=line)
            rows.append(row)
    if not header_seen:
        errors.append({"source_file": path.name, "line_number": None,
                       "reason": "Header record not found", "raw_record": None})
    return rows, errors


def parse_redemption_file(path):
    path = Path(path)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [], [{"source_file": path.name, "reason": f"Invalid JSON: {exc}"}]
    if not isinstance(payload, dict):
        return [], [{"source_file": path.name, "reason": "JSON root must be an object"}]
    member_id, feed_date = payload.get("member_id"), payload.get("feed_date")
    transactions = payload.get("redemptions")
    if not isinstance(transactions, list):
        return [], [{"source_file": path.name, "reason": "redemptions must be an array"}]
    errors, rows = [], []
    if not member_id:
        errors.append({"source_file": path.name, "reason": "member_id is mandatory"})
    for index, txn in enumerate(transactions, 1):
        if not isinstance(txn, dict):
            errors.append({"source_file": path.name, "transaction_index": index,
                           "reason": "Redemption must be an object"})
            continue
        rows.append({
            "member_id": str(member_id) if member_id is not None else None,
            "feed_date": feed_date, "txn_id": txn.get("txn_id"),
            "txn_date": txn.get("txn_date"), "partner": txn.get("partner"),
            "miles_redeemed": txn.get("miles_redeemed"), "status": txn.get("status"),
            "source_file": path.name, "transaction_index": index,
        })
    return rows, errors
