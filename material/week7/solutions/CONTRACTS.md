# Recitation 7 contracts

Every task runs on a fresh in-memory SQLite database built from
`material/week7/sql/seed.sql` with `PRAGMA foreign_keys = ON`. Each task has a
starter (`<task>.stub.sql`) and a reference (`<task>.solution.sql`).
`expected.json` is the single contract used by the page, both notebooks' self-checks,
and `tools/verify_week7.sh`; `schedules.json` holds the paper schedules of
Exercise 3 and optional practice 5, the lock schedules of Exercise 3 and optional
practice 7, and the dirty-read schedule of optional practice 6.

- **`ddl` tasks** (`advisor`, `phone`): the starter's DDL runs first, then the table's
  primary key must be `primary_key` (read with `PRAGMA table_info`). Each trial in
  `trials` is inserted into `columns`: `rejected_by: null` means it must be accepted;
  otherwise SQLite must reject it with a message containing that text (`UNIQUE`,
  `FOREIGN KEY`, `NOT NULL`; matching ignores case). Trials with `"shown": false` are
  hidden extra checks and print nothing.
- **`transaction` tasks** (`tx-rollback`, `tx-commit`): the script is split into
  statements (comments and semicolons inside strings are handled). It must start with
  `BEGIN`, contain no second `BEGIN`, and contain exactly one `COMMIT` or `ROLLBACK`;
  after that statement only `SELECT` statements are allowed. The runner executes the
  statements in order with `sqlite3` in autocommit mode (no implicit transactions),
  prints every `SELECT` result, stops at the first SQLite error, and reads the watched
  table twice: `at_end` just before the `COMMIT`/`ROLLBACK`, and `after` it. Rows are
  ordered by the listed `columns` and must equal `at_end` and `after` exactly
  (`null` is SQL NULL). `requires` lists keywords the script must contain, with
  comments removed.
- **Starters must fail their check.** `advisor.stub.sql` has no key and allows NULL;
  `phone.stub.sql` is the wrong key itself; the transaction starters are comment-only.
- **Schedules.** Each step is a transaction, an operation (`r` or `w`), and a data
  item, such as `T1rA`. A read copies the item into the transaction's private copy; a
  write evaluates the transaction's expression for that item (`value` is the private
  copy) and stores the result. `edges` lists the precedence-graph edges
  (same item, different transactions, at least one write), and `cycle` is whether the
  graph has a cycle. The harness re-derives every schedule and checks that the page
  quotes the same final values (`page`).
- **Locks** (`locks` in `schedules.json`). An event inside a program is two
  characters: `XA` or `SA` (lock exclusive or shared), `UA` (unlock), `rA`, `wB`. A
  request is granted when every other holder has a shared lock, so the only holder of
  `SA` may upgrade to `XA`. A program is two-phase when no lock request follows its
  first unlock. The harness checks:
  - `compatibility` (optional practice 7a): each request is granted or waits as
    `requests` says, given the locks `held`.
  - `s1_two_phase` (Exercise 3, part 3): every program is two-phase; `run_locks` lets
    each ready transaction issue one event per round and blocks an incompatible request
    until it is granted. The requests that waited (`waits`), the order of reads and
    writes (`order`, which must equal the serial schedule T1 then T2), and the final
    values must match, with no deadlock; the page must quote `page`.
  - `s1_early_release` (Exercise 3, part 4): `replay_locks` issues `events` named
    `T1XA`, `T2rB`, `T1UA` in the given order; every request must be grantable, no
    transaction may be two-phase, and the reads and writes must reproduce the schedule
    `schedule` (S1) and its final values.
  - `deadlock` (Exercise 3, part 5): the waiting requests (`waits`) must end in a
    deadlock. The `victim` is then rolled back from the stored values, its locks are
    released, the other transaction runs to completion, and the victim starts again;
    the final values and the page must match `final` and `page`.
  - `upgrade_deadlock` (optional practice 7b): shared locks first; both upgrades must
    wait forever.
- **Two-connection demonstrations** (Exercise 2, part 3 and Exercise 3, part 6):
  `material/week7/checks/py.lock-demo.py` and `java.lock-demo.java` build a temporary
  file holding `Account` only, open two connections with a one-second busy timeout, and
  print (a) what T2 reads while T1 is uncommitted, (b) the error T2 gets from
  `BEGIN IMMEDIATE`, and (c) what T2 reads after T1 commits. T2's reads stay outside an
  explicit transaction: in SQLite's default journal mode an open read transaction on T2
  would block T1's commit. Both connections close before the temporary folder is
  deleted.
  `py.reader-demo.py` and `java.reader-demo.java` do the reverse on purpose: T2 keeps a
  read transaction open (`BEGIN`, then a `SELECT` of account 2), T1's `BEGIN IMMEDIATE`
  and `UPDATE` of account 1 succeed, T1's `COMMIT` fails with `database is locked`
  after the busy timeout, and after T2's `COMMIT` the retried `COMMIT` succeeds, so
  account 1 holds 200. A failed `COMMIT` leaves the transaction open, which is why it
  can be retried.
