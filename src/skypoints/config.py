from datetime import date

MEMBER_FIELDS = [
    "member_name", "member_id", "enrollment_date", "last_flight_date",
    "tier_code", "agent_name", "state", "country", "dob", "is_active",
]
DATE_FORMAT = "%Y%m%d"
# Assumption: source DOB is DDMMYYYY; confirm because 03051985 is ambiguous.
DOB_FORMAT = "%d%m%Y"
MAX_LENGTHS = {
    "member_name": 255, "member_id": 18, "tier_code": 5,
    "agent_name": 255, "state": 5, "country": 5,
}
VALID_ACTIVE_FLAGS = {"A", "I"}
STALE_AFTER_DAYS = 90
