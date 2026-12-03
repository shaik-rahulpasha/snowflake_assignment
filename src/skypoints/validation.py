from datetime import datetime
from .config import DOB_FORMAT, DATE_FORMAT, MAX_LENGTHS, VALID_ACTIVE_FLAGS


def _date(value, fmt, field, errors):
    if value in (None, ""):
        return None
    try:
        return datetime.strptime(str(value), fmt).date()
    except ValueError:
        errors.append(f"{field} must match format {fmt}")
        return None


def validate_member(row):
    errors, out = [], dict(row)
    for field in ("member_name", "member_id", "enrollment_date"):
        if not out.get(field):
            errors.append(f"{field} is mandatory")
    for field, limit in MAX_LENGTHS.items():
        value = out.get(field)
        if value is not None and len(str(value)) > limit:
            errors.append(f"{field} exceeds maximum length {limit}")
    if out.get("member_id") and not str(out["member_id"]).isalnum():
        errors.append("member_id must contain only alphanumeric characters")
    enrollment = _date(out.get("enrollment_date"), DATE_FORMAT, "enrollment_date", errors)
    flight = _date(out.get("last_flight_date"), DATE_FORMAT, "last_flight_date", errors)
    dob_raw = out.get("dob")
    dob = None
    if dob_raw not in (None, ""):
        dob = _date(dob_raw, DOB_FORMAT, "dob", []) 
        if dob is None:
            dob = _date(dob_raw, DATE_FORMAT, "dob", errors)
    if out.get("is_active"):
        flag = str(out["is_active"]).upper()
        if flag not in VALID_ACTIVE_FLAGS:
            errors.append("is_active must be A or I")
        out["is_active"] = flag
    if enrollment and flight and flight < enrollment:
        errors.append("last_flight_date cannot precede enrollment_date")
    if enrollment and dob and dob > enrollment:
        errors.append("dob cannot be later than enrollment_date")
    out["enrollment_date_parsed"] = enrollment
    out["last_flight_date_parsed"] = flight
    out["dob_parsed"] = dob
    out["country"] = str(out["country"]).strip().upper() if out.get("country") else None
    return (None, errors) if errors else (out, [])


def validate_redemption(row):
    errors = []
    for field in ("member_id", "txn_id", "txn_date", "partner", "miles_redeemed", "status"):
        if row.get(field) in (None, ""):
            errors.append(f"{field} is mandatory")
    if row.get("txn_date"):
        try:
            datetime.strptime(str(row["txn_date"]), "%Y%m%d")
        except ValueError:
            errors.append("txn_date must match format %Y%m%d")
    try:
        if int(row.get("miles_redeemed")) < 0:
            errors.append("miles_redeemed cannot be negative")
    except (TypeError, ValueError):
        errors.append("miles_redeemed must be an integer")
    return errors
