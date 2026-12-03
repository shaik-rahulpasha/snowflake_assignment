from skypoints.validation import validate_member, validate_redemption


def test_missing_mandatory_member_fields_rejected():
    normalized, errors = validate_member({"member_name":None,"member_id":None,"enrollment_date":None})
    assert normalized is None
    assert any("member_id is mandatory" in e for e in errors)


def test_invalid_redemption_rejected():
    errors = validate_redemption({"member_id":"1","txn_id":"T1","txn_date":"20241399",
                                  "partner":"P","miles_redeemed":-1,"status":"DONE"})
    assert any("txn_date" in e for e in errors)
    assert any("negative" in e for e in errors)
