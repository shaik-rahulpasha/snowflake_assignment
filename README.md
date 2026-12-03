# SkyPoints Data Engineering Assessment

Complete reference implementation for the supplied Incubyte Data Engineer assessment.

## Deliverables
- Pipe-delimited H/D member file parser.
- JSON redemption feed parser (one row per redemption).
- Mandatory/type/length/business-rule validations and rejected-record outputs.
- Age and stale-member derivations.
- Latest-valid-record-wins deduplication and country routing.
- Snowflake DDL and warehouse transformation SQL.
- Pytest automated tests.

## Run locally
Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
pytest -q
```

Place member files in `data/members/` and redemption JSON files in `data/redemptions/`.

```bash
skypoints-etl --members data/members --redemptions data/redemptions --output output --as-of 2024-01-15
```

Or without installing:
```bash
PYTHONPATH=src python -m skypoints.cli --members data/members --redemptions data/redemptions --output output --as-of 2024-01-15
```

Outputs: `raw_members.jsonl`, `staging_members.csv`, `rejected_members.csv`, `country_<CODE>.csv`, `redemption_transactions.csv`, `rejected_redemptions.csv`.

## Input contract
Member file sample:
```text
|H|Member_Name|Member_Id|Enrollment_Date|Last_Flight_Date|Tier_Code|Agent_Name|State|Country|DOB|Is_Active
|D|Elena|223457|20101012|20121013|GLD|Sam|CA|USA|03051985|A
```
The leading pipe is accepted. The header has 10 named fields after `H`; each detail row has 10 values after `D` (Member_Name through Is_Active). The `Post Code` field appears in the detailed specification but not in the sample layout, so it is not parsed in this version.

## Key assumptions requiring confirmation
1. DOB `03051985` is interpreted as DDMMYYYY. It is ambiguous; confirm with the source owner.
2. Member ID length 18 is treated as a maximum, not exact length, because examples have 4–6 characters. Member IDs remain strings.
3. The source layout lacks a source update timestamp/sequence. Latest-record-wins uses a source timestamp if supplied; otherwise filename date `YYYYMMDD`, then record order. This fallback cannot guarantee true business recency. Request a source-generated timestamp or sequence.
4. Country values are uppercased but not mapped (`AU` vs `AUS`, `PHIL` etc.). Use a maintained country reference table once codes are agreed.
5. Missing last-flight date yields `stale_member = false` (unknown is not assumed stale).
6. `A` and `I` are accepted active flags; confirm the source code set.

## Latest-record-wins
The pipeline selects one latest valid profile per `member_id`, then writes a complete country snapshot. If a member moves from IND to USA, that member appears in the USA snapshot and is absent from the IND snapshot on the next run. In a persistent warehouse, MERGE the new country assignment and delete/expire the old assignment atomically.

## Scale
The Python implementation is for assessment-sized local files and is not a billion-row processing engine. At billions/day, land immutable files in object storage, bulk-load with Snowflake `COPY INTO`, transform/deduplicate/flatten in warehouse SQL, process incrementally with MERGE, partition/prune by ingestion date, orchestrate with Airflow/Dagster/managed orchestration, and implement retries, idempotency, quarantine, reconciliation and monitoring. Avoid creating thousands of physical country tables unless required; a country column/partition plus access controls is often easier to operate.

## Suggested Git commit sequence
```bash
git init
git add README.md docs && git commit -m "docs: define scope and architecture"
git add src && git commit -m "feat: implement source parsing and ETL transformations"
git add sql && git commit -m "feat: add Snowflake DDL and transformation SQL"
git add tests && git commit -m "test: add parsing validation and transformation tests"
```
Create real commits as you implement; do not fabricate history.

## Join redemption to member
Join `redemption_transactions.member_id` to the current member profile's `member_id`. For historical attribution, join to a member-history table using transaction date between effective start/end dates, rather than joining only to the current profile.

## Submission checklist
- Confirm DOB format, source recency field, postcode discrepancy and country-code mapping.
- Run `pytest -q` and local CLI against supplied sample files.
- Inspect rejected records.
- Do not publish confidential partner/member data.
- Push the reviewed project to a public repository if allowed by the assessment.


## Country-specific source adapters (updated after reviewing sample layouts)

The assessment's actual country sheets are not identical:

- **USA CSV:** `ID`, `Name`, `TierCode`, `Enrollment`, `FlightDate`. DOB is not supplied.
- **AUS Excel:** `Unique ID`, `Member Name`, `Tier Type`, `Date of Birth`, `Date of Enrollment`, `Date of Flight`.
- **IND Excel:** `ID`, `Name`, `DOB`, `TierCode`, `EnrollmentDate`, `Individual or Corporate`, `Flight Date`.

`src/skypoints/source_adapters.py` maps these schemas into the canonical staging columns. USA unpadded numeric dates such as `6152022` are interpreted as MDDYYYY / MMDDYYYY; AUS ISO dates are normalized; IND Excel dates are normalized from Excel date cells or M/D/YYYY text. Missing DOB remains NULL. Since country files do not contain `Is_Active`, the adapter sets it to `A` as a documented operational default; confirm whether this default is acceptable or whether the target should represent unknown active status as NULL. The IND member type is retained in `member_type`.

File naming should include the country code, e.g. `USA.csv`, `AUS.xlsx`, `IND.xlsx`, so the CLI can select the correct adapter. If files use other names, update the adapter routing in `pipeline.py`.
