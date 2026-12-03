from pathlib import Path
from skypoints.source_adapters import parse_country_file


def test_usa_csv_adapter_normalizes_unpadded_dates(tmp_path):
    p = tmp_path / "USA_20240115.csv"
    p.write_text("ID,Name,TierCode,Enrollment,FlightDate\n1,Sam,PLT,6152022,8202022\n")
    rows, errors = parse_country_file(p, "USA")
    assert not errors
    assert rows[0]["member_id"] == "1"
    assert rows[0]["enrollment_date"] == "20220615"
    assert rows[0]["last_flight_date"] == "20220820"
    assert rows[0]["dob"] is None


def test_ind_member_type_is_preserved(tmp_path):
    p = tmp_path / "IND_20240115.csv"
    p.write_text("ID,Name,DOB,TierCode,EnrollmentDate,Individual or Corporate,Flight Date\n"
                 "2,Rahul,8/13/1982,GLD,3/5/2022,C,3/10/2022\n")
    rows, errors = parse_country_file(p, "IND")
    assert not errors
    assert rows[0]["member_type"] == "C"
    assert rows[0]["dob"] == "19820813"
    assert rows[0]["enrollment_date"] == "20220305"
