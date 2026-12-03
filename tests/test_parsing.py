import json
from skypoints.parsing import parse_member_file, parse_redemption_file


def test_member_file_parser(tmp_path):
    p = tmp_path / "members_20240115.txt"
    p.write_text("|H|Member_Name|Member_Id|Enrollment_Date|Last_Flight_Date|Tier_Code|Agent_Name|State|Country|DOB|Is_Active\n"
                 "|D|Elena|223457|20101012|20121013|GLD|Sam|CA|USA|03051985|A\n")
    rows, errors = parse_member_file(p)
    assert not errors
    assert rows[0]["member_id"] == "223457"
    assert rows[0]["country"] == "USA"


def test_redemption_json_flattens_array(tmp_path):
    p = tmp_path / "feed.json"
    p.write_text(json.dumps({"member_id":"223457","feed_date":"20240115","redemptions":[
        {"txn_id":"RX1","txn_date":"20240110","partner":"AeroLink","miles_redeemed":12000,"status":"COMPLETED"},
        {"txn_id":"RX2","txn_date":"20240113","partner":"SkyPoints","miles_redeemed":5000,"status":"PENDING"}]}))
    rows, errors = parse_redemption_file(p)
    assert not errors
    assert len(rows) == 2
    assert rows[1]["txn_id"] == "RX2"
