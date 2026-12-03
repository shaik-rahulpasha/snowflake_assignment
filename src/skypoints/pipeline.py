import csv
import json
from pathlib import Path
from .parsing import parse_member_file, parse_redemption_file
from .source_adapters import parse_country_file
from .transform import process_members, process_redemptions


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    cooked = []
    for row in rows:
        cooked.append({k: v.isoformat() if hasattr(v, "isoformat") else v for k, v in row.items()})
    fields = list(dict.fromkeys(k for row in cooked for k in row))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(cooked)


def run_pipeline(member_dir, redemption_dir, output_dir, as_of):
    member_dir, redemption_dir, output_dir = map(Path, (member_dir, redemption_dir, output_dir))
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_members, parse_errors = [], []
    for path in sorted(p for p in member_dir.iterdir() if p.is_file()):
        stem = path.stem.upper()
        country = next((code for code in ("USA", "AUS", "IND") if code in stem), None)
        if country and path.suffix.lower() in {".csv", ".xlsx", ".xlsm"}:
            rows, errors = parse_country_file(path, country)
        else:
            rows, errors = parse_member_file(path)
        raw_members.extend(rows)
        parse_errors.extend(errors)
    winners, country_rows, rejected_members = process_members(raw_members, as_of)
    rejected_members.extend(parse_errors)
    with (output_dir / "raw_members.jsonl").open("w", encoding="utf-8") as handle:
        for row in raw_members:
            handle.write(json.dumps(row, default=str) + "\n")
    write_csv(output_dir / "staging_members.csv", winners)
    write_csv(output_dir / "rejected_members.csv", rejected_members)
    for country, rows in sorted(country_rows.items()):
        write_csv(output_dir / f"country_{country}.csv", rows)

    raw_txns, txn_parse_errors = [], []
    for path in sorted(redemption_dir.glob("*.json")):
        rows, errors = parse_redemption_file(path)
        raw_txns.extend(rows)
        txn_parse_errors.extend(errors)
    valid_txns, rejected_txns = process_redemptions(raw_txns)
    rejected_txns.extend(txn_parse_errors)
    write_csv(output_dir / "redemption_transactions.csv", valid_txns)
    write_csv(output_dir / "rejected_redemptions.csv", rejected_txns)
    return {
        "raw_member_records": len(raw_members), "winning_members": len(winners),
        "country_tables": len(country_rows), "rejected_members": len(rejected_members),
        "redemption_transactions": len(valid_txns), "rejected_redemptions": len(rejected_txns),
    }
