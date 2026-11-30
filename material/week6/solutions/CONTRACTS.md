# Recitation 6 SQL contracts

Every task runs on a fresh in-memory SQLite database built from
`material/week6/sql/seed.sql` with `PRAGMA foreign_keys = ON`. Each task has a
starter (`<task>.stub.sql`) and a reference (`<task>.solution.sql`).
`expected.json` is the single contract used by the page, both notebooks' self-checks,
and `tools/verify_week6.sh`.

- **Query tasks** (`e1-*`, `q1`–`q6`, `d1`–`d4`): the result rows must equal `rows`
  (values compared exactly; `null` is SQL NULL). With `"ordered": true` the order
  must match too; otherwise rows are compared as a multiset, so duplicates count.
  Column names are not checked. `requires` lists keywords the query must contain
  (case and spacing are ignored).
- **`e2-ddl`**: built from the `[base]` part of the seed, then the student's DDL, then
  the `[takes-data]` rows, which must all be accepted. Each trial insertion must be
  rejected by the named constraint (matched against the SQLite error message) or,
  for `null`, accepted. Trials with `"shown": false` are hidden extra checks.
- **`e2-dml`**: run on the full seed. Afterwards `Takes` (ordered by `sid, cid`) must
  equal `takes`, and exactly `changes` rows may have been changed in total.
- Starters must fail their check: comment-only starters return no result, and the
  `d*` starters are the buggy queries themselves.
