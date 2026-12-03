from datetime import datetime
from collections import defaultdict
from .config import STALE_AFTER_DAYS
from .validation import validate_member, validate_redemption


def derive_member_fields(row, as_of):
    result = dict(row)
    dob, flight = result.get("dob_parsed"), result.get("last_flight_date_parsed")
    result["age"] = (as_of.year - dob.year - ((as_of.month, as_of.day) < (dob.month, dob.day))) if dob else None
    result["stale_member"] = ((as_of - flight).days > STALE_AFTER_DAYS) if flight else False
    result["as_of_date"] = as_of.isoformat()
    return result


def recency_key(row):
    # Prefer a source event timestamp if supplied by an extended source contract.
    timestamp = row.get("source_updated_at")
    if timestamp:
        try:
            parsed = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00"))
            return (2, parsed.timestamp(), int(row.get("source_record_number") or 0))
        except ValueError:
            pass
    return (1, str(row.get("source_file_date") or "0001-01-01"),
            int(row.get("source_record_number") or 0))


def process_members(raw_rows, as_of):
    valid, rejected = [], []
    for raw in raw_rows:
        normalized, errors = validate_member(raw)
        if errors:
            rejected.append({**raw, "rejection_reasons": " | ".join(errors)})
        else:
            valid.append(derive_member_fields(normalized, as_of))
    latest = {}
    for row in valid:
        key = row["member_id"]
        if key not in latest or recency_key(row) > recency_key(latest[key]):
            latest[key] = row
    winners = list(latest.values())
    by_country = defaultdict(list)
    for row in winners:
        if not row.get("country"):
            rejected.append({**row, "rejection_reasons": "country is required for country routing"})
        else:
            by_country[row["country"]].append(row)
    return winners, dict(by_country), rejected


def process_redemptions(raw_rows):
    valid, rejected, seen = [], [], set()
    for row in raw_rows:
        errors = validate_redemption(row)
        txn_id = row.get("txn_id")
        if txn_id in seen:
            errors.append("duplicate txn_id")
        if txn_id:
            seen.add(txn_id)
        if errors:
            rejected.append({**row, "rejection_reasons": " | ".join(errors)})
        else:
            normalized = dict(row)
            normalized["miles_redeemed"] = int(normalized["miles_redeemed"])
            valid.append(normalized)
    return valid, rejected
