# Design decisions and assumptions

## Source-specific schemas reviewed
- USA CSV: `ID`, `Name`, `TierCode`, `Enrollment`, `FlightDate`. DOB is absent.
- AUS workbook: `Unique ID`, `Member Name`, `Tier Type`, `Date of Birth`, `Date of Enrollment`, `Date of Flight`. DOB can be NULL.
- IND workbook: `ID`, `Name`, `DOB`, `TierCode`, `EnrollmentDate`, `Individual or Corporate`, `Flight Date`.

The adapters map these fields to one canonical member model. IND member type is retained as `member_type`. USA DOB remains NULL. The country files do not supply active status, agent, state or postcode. The adapter currently sets `is_active='A'` as an explicit assumption; confirm with the source owner or change it to NULL.

## Unresolved source-contract issues
1. Latest-record-wins requires a source update timestamp or monotonic sequence. It is not present in the screenshots. Current fallback is dated filename then row order; this cannot guarantee business recency across files.
2. USA numeric dates are interpreted as MDDYYYY / MMDDYYYY after zero-padding (for example `6152022` becomes 06/15/2022).
3. AUS dates are ISO date cells/strings; IND dates are Excel date cells or M/D/YYYY strings.
4. Member IDs are strings. The source examples do not establish whether leading zeroes or maximum lengths apply.
5. Country aliases need a controlled reference mapping if source country codes differ.
6. A physical country table per country is implemented for the assignment, but one partitioned member table is usually easier to operate at scale.
