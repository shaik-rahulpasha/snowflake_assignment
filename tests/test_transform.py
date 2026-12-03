from datetime import date
from skypoints.transform import process_members, process_redemptions


def row(member_id, country, file_date, recno):
    return {"member_name":"Ravi","member_id":member_id,"enrollment_date":"20100101",
            "last_flight_date":"20231001","tier_code":"SLV","agent_name":"Sam",
            "state":"TN","country":country,"dob":"03051985","is_active":"A",
            "source_file_date":file_date,"source_record_number":recno}


def test_latest_record_routes_member_to_new_country():
    winners, countries, rejected = process_members([
        row("223458","IND","20240114",1), row("223458","USA","20240115",1)
    ], date(2024,1,15))
    assert len(winners) == 1
    assert "USA" in countries
    assert "IND" not in countries
    assert not rejected


def test_age_and_stale_fields_derived():
    winners, countries, rejected = process_members([row("223458","IND","20240115",1)], date(2024,1,15))
    assert winners[0]["age"] == 38
    assert winners[0]["stale_member"] is True


def test_duplicate_redemption_id_rejected():
    txn = {"member_id":"1","txn_id":"TX1","txn_date":"20240101","partner":"A",
           "miles_redeemed":10,"status":"COMPLETED"}
    valid, rejected = process_redemptions([txn, txn])
    assert len(valid) == 1
    assert len(rejected) == 1
