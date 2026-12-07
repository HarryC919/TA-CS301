# Recitation 7 — E-R Models and Transactions

Status: approved layout (2026-12-06, "如果确认是 Silberschatz 就直接推进"); the lecture
slides (L6-2, Entity-Relationship Model) were read the same day and the E-R part was
aligned with them in section 10. Later the same day the owner confirmed that the
concurrency control lecture is finished before the session, so it joined the core path
(section 11). On 2026-12-07 the owner asked for three core exercises instead of
five, because students work slowly (section 12). Materials are built from this layout.

This is the Tuesday session of Week 7 (2026-12-08) and the last recitation of the
course. As usual, it covers the latter half of the previous week's lectures (the
E-R model, which Recitation 6's layout left for this session) and the current
week's lectures delivered before the session (transactions and concurrency control).
Recovery systems come later in Week 7, so the core path does not assume them and they
appear only in optional practice.

## 1. Scope and learning goals

Students should be able to:

- Read an E-R diagram in the lecture's notation: name its entity sets, relationship
  sets, and attributes; classify attributes as composite, multivalued, or derived;
  state the mapping cardinality of each relationship from its arrows and lines.
- Choose the primary key of a relationship schema from its cardinality (many-to-many:
  both keys; many-to-one: the key of the "many" side) and explain what goes wrong
  when the key is on the wrong side.
- Recognize redundant attributes (the primary key of another entity set, stored
  beside the relationship set that already records the association) and explain why
  such an attribute can return when a many-to-one relationship is combined.
- Identify a weak entity set, its identifying relationship, its discriminator, and
  its primary key.
- Reduce an E-R diagram to relational schemas and write the matching
  `CREATE TABLE` in SQLite, with keys and foreign keys that enforce the diagram.
- Explain ACID, use `BEGIN`, `COMMIT`, and `ROLLBACK` in SQLite, and say what another
  connection can see before and after a commit.
- Trace an interleaved schedule of two transactions, identify a lost update, and
  decide conflict serializability with a precedence graph.
- Take shared and exclusive locks by the two-phase locking protocol: tell granted
  requests from waiting ones, find where a transaction waits, explain why the result
  is conflict-serializable and why both phases are needed, and trace a deadlock and
  its resolution.

Prerequisites: Recitation 6 (`CREATE TABLE` with keys and foreign keys; the notebook
environment) and the lectures on the E-R model, transactions, and concurrency control.
The Java notebook needs internet access once for the pinned SQLite JDBC
driver, as in Recitation 6.

## 2. Proposed page order

1. **Overview:** scope, goals, prerequisites, suggested session path, how to run SQL.
2. **Review A — The E-R model, read from one diagram.**
3. **Review B — Transactions.**
4. **Review C — Concurrency control.**
5. **The practice database** (the diagram and the tables it becomes).
6. **Core practice:** three exercises, about 40 minutes.
7. **Optional practice:** A, more E-R mapping; B, more schedules, locks, and recovery.
8. **Discussion and exit check.**
9. **References** and the notebook downloads.

One page with direct anchors, as in Recitation 6. No Extra section this week.

## 3. Concept review — approximately 17 minutes

### A. The E-R model (about 7 minutes)

Terms and notation follow the lecture (Silberschatz, Chapter 6).

- **Design, then implementation.** The E-R diagram describes the enterprise; the
  relational schemas are what the DBMS stores.
- **Notation.** An entity set is a rectangle in two parts: its name, then its
  attributes with the primary key underlined. A relationship set is a diamond joined
  to its entity sets by lines. A descriptive attribute is a separate rectangle joined
  by a dashed line. When an entity set appears twice, the lines carry role names.
- **Complex attributes:** simple or composite (components written under the name),
  single-valued or multivalued (`{phone}`), derived (`age()`, computed from a base
  attribute and not stored).
- **Mapping cardinalities** of binary relationships: one-to-one, one-to-many,
  many-to-one, many-to-many. An arrow points to the "one" side. **Participation:**
  double line for total, single line for partial. The alternative `min..max` limits
  say the same thing (`1..1`, `0..*`).
- **Primary keys.** An entity set's key identifies its entities. A relationship
  set's key follows from its cardinality: many-to-many, the union of both keys;
  many-to-one, the key of the "many" side; one-to-one, either key.
- **Weak entity sets:** a double rectangle that cannot be identified by its own
  attributes; the discriminator is underlined with a dashed line; the identifying
  relationship is a double diamond with total participation of the weak entity set;
  the primary key is the identifying entity set's key plus the discriminator.
- **Redundant attributes.** An attribute that is the primary key of another entity
  set, stored next to a relationship set that already records the same association
  (`dept_name` in `instructor` beside `inst_dept`), is redundant: a good E-R design
  removes it.
- **Reduction to relational schemas**, one line each in a table:

  | In the diagram | In the relational schema |
  | --- | --- |
  | Entity set | A schema with its simple attributes |
  | Composite attribute | One attribute per component, none for the composite itself |
  | Multivalued attribute | A new schema holding the owner's primary key and the attribute, with a foreign key back |
  | Derived attribute | Nothing |
  | Weak entity set | A schema with its own attributes plus the identifying key, and a foreign key |
  | Relationship set | The union of the primary keys plus descriptive attributes; a foreign key for each entity set; role names for attribute names |
  | Many-to-one relationship with total participation on the "many" side | May be combined into that entity set's schema, so the redundant attribute returns as a foreign key |

- One worked example on the practice diagram: `takes` becomes `Takes(sid, cid, grade)`
  with primary key `(sid, cid)`, the table students used in Recitation 6.

### B. Transactions (about 5 minutes)

- A transaction is a logical unit of work. `BEGIN` starts it; `COMMIT` keeps all of
  its changes, `ROLLBACK` discards all of them.
- ACID, with one sentence and one example each, and the transaction states
  (active, partially committed, committed, failed, aborted).
- Why transactions interleave, and what goes wrong without isolation: lost update,
  dirty read, unrepeatable read.
- Serial schedules, conflict-serializable schedules, and the precedence-graph test:
  draw Ti → Tj whenever Ti's operation comes before Tj's conflicting operation (same
  data item, different transactions, at least one write). A cycle means the schedule
  is not conflict-serializable.
- SQLite callout: one writer at a time; uncommitted changes are invisible to other
  connections; a second writer waits, then receives "database is locked".

### C. Concurrency control (about 5 minutes)

Terms and notation follow Silberschatz, Chapter 18; the lecture slides for this part
were not available when the materials were written.

- Why a protocol: a DBMS acts at each operation and cannot test a finished schedule.
- Lock modes: shared for reading, exclusive for writing; the compatibility table; an
  upgrade by the only holder of a shared lock.
- Two-phase locking: growing phase, shrinking phase; every schedule of transactions
  that follow it is conflict-serializable (one-sentence reason).
- What it does not guarantee: deadlock; the DBMS detects or times out, aborts a
  victim, and runs it again.
- SQLite callout: one lock for the whole file; a reader blocks a writer even on
  another row; larger DBMSs lock rows or pages or keep several versions.

## 4. The practice database

Recitation 6's tables, presented as the result of a design in the lecture's notation,
plus two small tables.

**The E-R diagram** (web page: one inline SVG with a legend; notebooks: the same
facts as a list):

- Entity sets:
  - `department`: dept_name (key), building.
  - `instructor`: iid (key), name, salary.
  - `student`: sid (key), sname, birth_date; address (composite: street, city,
    postal_code); {phone} (multivalued); age() (derived from birth_date).
  - `course`: cid (key), title, credits.
  - `section` (weak): sec_id, semester, year (discriminator).
- Relationship sets:
  - `stud_dept`: student–department, many-to-one from student to department;
    partial participation of student (some students are undeclared).
  - `advisor`: student–instructor, many-to-one from student to instructor; every
    student has exactly one advisor, an instructor may advise many (total
    participation of student).
  - `takes`: student–course, many-to-many, with descriptive attribute grade; partial
    participation on both sides (Fay takes nothing, nobody takes PH101).
  - `prereq`: course–course, many-to-many, role names course_id and prereq_id.
  - `sec_course`: section–course, the identifying relationship (double diamond).

**The tables:**

- `Student(sid, sname, major, street, city, postal_code, birth_date)`: the six
  Recitation 6 students. `major` is `stud_dept` combined with `student`; it is NULL
  for Fay because participation is partial. The address is flattened into three
  columns; there is no age column.
- `Course(cid, title, credits)` and `Takes(sid, cid, grade)`: as in Recitation 6,
  with Course reduced to the attributes of the diagram.
- `Instructor(iid, name, salary)`: 1 Ivy 9000, 2 Jon 9500, 3 Kim 8800, 4 Leo 9200.
- `Account(id, balance)` with `CHECK (balance >= 0)`: 1 has 300, 2 has 500, 3 has 80.
  It is used only by the transaction exercises.
- `Advisor`, `StudentPhone`, and `Section` do not exist yet: the first two are built
  in Exercise 1, the third on paper.

## 5. Core practice — approximately 40 minutes

The format follows Recitation 6: SQL starter editors on the page; in the notebooks, a
starter cell and a check cell for each SQL task, and Markdown answer cells for every
written question. A transaction task is a short list of SQL statements. It must start
with `BEGIN` and contain exactly one `COMMIT` or `ROLLBACK`; only `SELECT` statements
may follow that statement. A helper runs the statements in order on one fresh copy of
the database, prints every `SELECT`, and stops at the first SQLite error. The
two-connection demonstrations come as ready-made cells, to be run after students
write down a prediction.

There are three exercises (section 12), with the durations the owner set (section
13): 12 + 12 + 16 minutes, plus a two-minute demonstration for students who have
time.

### Exercise 1. From the diagram to tables — 12 minutes (written + SQL)

1. **Read the diagram (3 min).** (a) For `takes`, `advisor`, and `stud_dept`, give the
   mapping cardinality and the primary key of the schema it becomes. *Takes:
   many-to-many, (sid, cid). Advisor: many-to-one from student to instructor, (sid).
   Stud_dept: many-to-one from student to department, (sid).* (b) Why is `section` a
   weak entity set? Name its identifying relationship and its discriminator, and
   write the schema of Section with its primary key and its foreign key. *Sections of
   different courses can share a (sec_id, semester, year); sec_course; (sec_id,
   semester, year); Section(cid, sec_id, semester, year), primary key all four
   attributes, cid → Course.*
2. **Redundant attributes (2 min).** A classmate adds `dept_name` and `iid` to the
   student entity set, next to `stud_dept` and `advisor`. Why are both redundant in
   an E-R design? Recitation 6's Student table does have `major`: why is that not a
   contradiction? *Each is the primary key of another entity set, and the
   relationship set already records the association. `major` is `stud_dept` combined
   with `student`, which is allowed for a many-to-one relationship; it is NULL for
   students without a department.*
3. **`CREATE TABLE Advisor` (5 min).** Every student has exactly one advisor; an
   instructor may advise many. The check inserts `(1, 1)` and `(2, 1)`, which must
   both be accepted, then requires `(1, 2)` to be rejected (Ana already has an
   advisor), `(3, 9)` to be rejected (there is no instructor 9), and `(4, NULL)` to
   be rejected. *Reference: `sid INTEGER PRIMARY KEY REFERENCES Student(sid), iid
   INTEGER NOT NULL REFERENCES Instructor(iid)`. SQLite reports the second advisor
   as a UNIQUE constraint failure on Advisor.sid.*
4. **Fix StudentPhone (2 min).** The starter declares `sid INTEGER PRIMARY KEY`, but
   a student may have several phone numbers. The check requires `(1, '555-0101')`
   and `(1, '555-0102')` both accepted, `(1, '555-0101')` again rejected, and
   `(9, '555-0100')` rejected. *Fix: `PRIMARY KEY (sid, phone)`.* Then: why does the
   Student table store the address in three columns and have no age column? *Address
   is composite and became three columns; age() is derived from birth_date and is
   not stored.*

- Written ("Explain your answer"): why `(sid, phone)` rather than `sid` alone? What
  would `PRIMARY KEY (iid)` in Advisor forbid, and what would it wrongly allow? Which
  two marks on `advisor` say "exactly one", and which two constraints in the table
  say the same? *With the key on sid alone a student appears at most once in the
  whole table. `PRIMARY KEY (iid)` forbids an instructor's second student and lets
  one student have two advisors. The arrow toward instructor (at most one) and the
  double line from student (at least one); in the table, the key on sid and
  `NOT NULL` on iid.*
- Hints: "In how many rows of the schema may one student, instructor, or course
  appear? The key has to identify one row."; "Is (sec_id, semester, year) alone enough
  to find one section without its course?"; "'Exactly one' also means the advisor is mandatory."

### Exercise 2. Transactions in SQLite — 12 minutes (SQL + run + written)

1. **Undo a change (4 min).** Chen's CS201 grade is set to A by mistake. Write one
   transaction: `BEGIN`, the `UPDATE`, a `SELECT` of that row, `ROLLBACK`, and the
   same `SELECT`. Predict both `SELECT` results before running. *A, then NULL; Takes
   is unchanged afterwards.* The check also requires the row to show A at the moment
   of the `ROLLBACK`, so a script that changes nothing fails.
2. **Commit a change (4 min).** Move 100 from account 1 to account 3 as one
   transaction ending in `COMMIT`. *Account becomes 200, 500, 180.*
3. **Two connections (4 min).** A ready-made cell opens a temporary database file
   with two connections, T1 and T2. T1 begins, subtracts 100 from account 1, and
   does not commit. Predict, then run:
   (a) What does T2's `SELECT` show for account 1? *300.*
   (b) What happens when T2 runs `BEGIN IMMEDIATE`? *It waits about one second and
   fails with "database is locked"; the Java driver's message starts with
   `[SQLITE_BUSY]`.*
   (c) After T1 commits: what does T2 see, and can it begin now? *200; yes.*

- Written: which ACID properties did the three parts show, and which one can a
  notebook not demonstrate? *Atomicity (part 1), consistency through the `CHECK`
  constraint (part 2), isolation (part 3). Durability needs a crash.*
- Hints: "`ROLLBACK` ends the transaction and undoes its changes; `COMMIT` ends it
  and keeps them." and "The DBMS does not let two transactions write at once."

### Exercise 3. Schedules and locks on paper — 16 minutes (written), plus a demonstration

T1 transfers 50 from A to B (`read A; A := A − 50; write A; read B; B := B + 50;
write B`). T2 adds 10% to A and to B. Initially A = B = 1000. The two serial results
are given: T1 then T2 gives A = 1045, B = 1155; T2 then T1 gives A = 1050, B = 1150.
Notation: `lock-X(A)`, `lock-S(A)`, `unlock(A)`; an incompatible request waits.

1. **S1 (4 min).** S1 = r1(A) r2(A) w1(A) w2(A) r1(B) r2(B) w1(B) w2(B). Trace it:
   what are the final A and B, and what happened to T1's work? *1100 and 1100; both
   of T1's updates are overwritten: a lost update.* Draw the precedence graph. *T1 → T2
   (r1(A) before w2(A), r1(B) before w2(B)) and T2 → T1 (r2(A) before w1(A), r2(B)
   before w1(B)): a cycle, so S1 is not conflict-serializable.*
2. **S2 (1 min).** S2 = r1(A) w1(A) r2(A) w2(A) r1(B) w1(B) r2(B) w2(B). Draw the
   graph and decide. *Only T1 → T2: no cycle, so S2 is conflict-serializable and
   equivalent to T1 then T2. Its result, 1045 and 1155, is that serial result.*
3. **Rewrite S1 with two-phase locking (5 min).** T1 and T2 both read and write A
   and B, so each takes exclusive locks. Insert the lock requests and the allowed
   unlocks. Where does T2 wait; what are the final values and the equivalent serial
   schedule; where are T1's two phases? *T2 waits at `lock-X(A)`, where r2(A) stood
   in S1; T1 takes B before its first unlock. Final A = 1045, B = 1155, the result of
   T1 then T2. Growing: `lock-X(A)` to `lock-X(B)`; shrinking: from `unlock(A)`.*
4. **Why two phases (3 min).** S1 cannot happen if both transactions follow the
   protocol. Which unlock would have to come early, and which lock would have to be
   requested after it, to make S1 possible? Which rule does that break, and what does
   it let happen? *T1 would have to unlock A right after r1(A), before r2(A), and lock
   A again before w1(A); T2 likewise releases A after r2(A) and requests it before
   w2(A). Each transaction then requests a lock after an unlock, which the protocol
   forbids. Both read A before either writes it, so T1's update is lost, as in part
   1. Every request in that version of S1 is grantable; only the two-phase rule
   excludes it.*
5. **Deadlock (3 min).** T3 moves 50 from A to B, T4 moves 50 from B to A; T3 locks
   A, T4 locks B, then each asks for the other's item. Which requests wait; what must
   the DBMS do and how does it find out; if T4 is the victim and starts again after
   T3, what are the final values? *T3's `lock-X(B)` and T4's `lock-X(A)` wait: a
   deadlock, found in the wait-for graph or by a timeout; abort a victim. T3 ends with
   950 and 1050; T4 then moves 50 back: A = 1000, B = 1000.*
6. **If you have time: a reader blocks the writer (2 min).** A second ready-made
   two-connection cell. T2 keeps a read transaction open after reading account 2; T1
   begins a write transaction and subtracts 100 from account 1 without committing.
   (a) Do T1's `BEGIN IMMEDIATE` and `UPDATE` succeed? *Yes.* (b) Does T1's `COMMIT`
   succeed while T2 still reads? *No: `database is locked` after about one second.*
   (c) After T2 commits, T1 retries `COMMIT`: what happens? *It succeeds; account 1
   holds 200.*

- Written: in the demonstration of Exercise 2, SQLite refused T2's `BEGIN IMMEDIATE`
  with an error; in part 3 here, the lock made T2 wait instead. What must T2 do next
  in each case? *Wait and continue, versus give up and start again; a lock manager
  waits for the transaction, SQLite's busy timeout returns an error.*
- Hints: "Give each transaction its own private copy of A and B; a write stores that
  copy."; "An edge needs the same data item, two different transactions, and at
  least one write."; "T1 cannot give up A until it has every lock it will ever need";
  "list what each transaction holds and what it waits for"; for the demonstration,
  "when does a writer need the exclusive lock: at the `UPDATE` or at the `COMMIT`?"
- Design constraint found while drafting: the reader's `SELECT` must sit inside an
  explicit `BEGIN`, so that the read transaction stays open; a failed `COMMIT` leaves
  T1's transaction open and can be retried (SQLite documents this for `COMMIT`), which
  the cell relies on for (c). The reader reads account 2 and the writer changes
  account 1, so that the blocking comes from the file-wide lock and not from the row.

Every value in this section was re-derived on 2026-12-06: the SQL outcomes with
SQLite 3.45.3 and 3.54.1 (and sqlite-jdbc 3.53.4.0 for the two-connection part), the
schedules with a small simulation. The harness rechecks all of them. Prototype
notebook helpers for Exercise 2 were also run in the real cs301-python and IJava
kernels: both reference scripts pass; an untouched stub, a script without `BEGIN`,
and an overdrawing transfer fail; and the two-connection cell prints the outputs
above and deletes its temporary file, also when re-run.

## 6. Optional practice

Collapsed reference answers on the page; notebooks give a scratch cell and the
expected outcomes.

### A. More E-R mapping

1. Write the schema and `CREATE TABLE Prereq` for `prereq`, using the role names as
   attribute names. Outcomes: `('CS201', 'CS101')` and `('CS201', 'MA101')`
   accepted; `('CS201', 'CS101')` again rejected; `('XX', 'CS101')` rejected;
   `('CS101', 'CS101')` accepted. Which `CHECK` would you add? *One that forbids a
   course from being its own prerequisite: `CHECK (course_id <> prereq_id)`.*
2. One-to-one: each student has at most one campus-card account, and each account
   belongs to exactly one student. What is the key of the relationship, and how do
   you declare the tables so that neither side appears twice? *Either key; for
   example `Account(id PRIMARY KEY, sid UNIQUE NOT NULL REFERENCES Student)`, or
   `Account(sid PRIMARY KEY REFERENCES Student, balance)`.*
3. **Combined or separate.** `stud_dept` is stored combined, as `Student.major`.
   (a) Write the separate schema for `stud_dept` and say when the separate schema
   would be necessary. *`StudDept(sid, dept_name)`; if a student could have several
   departments, the relationship would be many-to-many and could not be combined.*
   (b) `advisor` is not stored as a table of its own in the lecture's design either.
   Write the student schema that results from combining advisor with student, and
   name the two constraints that still give "exactly one". *Student gains `iid
   INTEGER NOT NULL REFERENCES Instructor(iid)`: NOT NULL gives at least one, and
   because iid sits in the Student row, whose key is sid, there is at most one.*
   (Moved from the written part of the old Exercise 2 on 2026-12-07.)
4. A `classroom(building, room_number, capacity)` entity set and a `sec_class`
   relationship relate sections to classrooms. Is `{building, room_number}`
   redundant in the section entity set? Which attributes does the section schema
   have after `sec_class` is combined? *Yes: they are classroom's primary key beside
   a relationship set. Section(cid, sec_id, semester, year, building, room_number).*

### B. More schedules, locks, and recovery

The recovery lecture comes after the session. Try that question after it.

5. **S3** = r1(A) w1(A) r2(A) w2(A) r2(B) w2(B) r1(B) w1(B), with T1 and T2 from
   Exercise 3. Draw the precedence graph and decide whether S3 is
   conflict-serializable. *T1 → T2 (w1(A) before r2(A) and w2(A)) and T2 → T1 (w2(B)
   before r1(B) and w1(B)): a cycle. A = 1045, B = 1150, neither serial order.*
6. **Dirty read.** T3 is `read A; read B`, which checks that A + B = 2000. Schedule:
   r1(A) w1(A) r3(A) r3(B). What does T3 read, why is that a dirty read, and what
   must happen to T3 if T1 then aborts? *950 and 1000, a total of 1950: T3 used a
   value that was never committed. T3 must be aborted too, which is why a schedule
   that reads only committed data is preferred.*
7. **Granted or waiting, and an upgrade deadlock.** (a) T1 holds `lock-X(A)`, T2
   holds `lock-S(B)`; each case starts from this state. T2: `lock-S(A)`; T1:
   `lock-X(B)`; T2: `lock-X(B)`, an upgrade; T3: `lock-S(B)`. Granted at once, or
   waiting? *(a) and (b) wait; (c) and (d) are granted.* (Moved from the old
   Exercise 5, part 1.) (b) In Exercise 3, part 3, T1 and T2 took exclusive locks on
   A in order to read it. Suppose they follow two-phase locking with shared locks
   instead: each takes `lock-S(A)`, reads A, and upgrades to `lock-X(A)` before
   writing. Show that both transactions wait for each other, and say what would have
   prevented it. *Both hold S(A); each upgrade waits for the other's shared lock, and
   neither releases anything before it has every lock: a deadlock. Taking X(A) from
   the start, as in Exercise 3, part 3, prevents it.*
8. **Recovery.** T1's log is `<T1 start>`, `<T1, A, 1000, 950>`, `<T1, B, 1000,
   1050>`, `<T1 commit>`. (a) The system crashes before `<T1 commit>` is written. What
   do A and B hold after recovery, and which operation gets them there? *1000 and
   1000, by undoing T1.* (b) It crashes after `<T1 commit>` is on disk but before the
   new values reach the data file. What do A and B hold after recovery? *950 and
   1050, by redoing T1.*

## 7. Discussion, feedback, and exit check

About 10 minutes:

- Compare `PRIMARY KEY (iid)` with `PRIMARY KEY (sid)` in Advisor. Which E-R rule
  does each one enforce, and which one breaks the diagram?
- `major` is redundant in the E-R diagram and present in the table. Which other
  lecture attributes make the same round trip?
- The demonstration in Exercise 2 ended with `database is locked`, and Exercise 3
  let T2 wait instead. SQLite has one lock for the whole file. What does that cost,
  and what do larger DBMSs do instead?

Feedback path: staged hints, check cells (trial insertions and table states), and
collapsed reference explanations.

Exit check: "(1) `Advisor(sid, iid)` is created without a primary key. Give two
insertions the DBMS then wrongly accepts, and the one-line fix. (2) In part 4 of
Exercise 3, a transaction released A and requested it again later. Which rule did it
break, and what can go wrong?" *`(1, 1)` and `(1, 2)`: two advisors for Ana; fix
`PRIMARY KEY (sid)`. The two-phase rule: a lock request after an unlock; both
transactions can read A before either writes it, and one update is lost.*

## 8. Next stage after approval

- `material/week7/sql/seed.sql` with its `[account]` marker.
- `material/week7/solutions/`: stubs and references for `advisor`, `phone` (whose
  starter is the wrong key), `tx-rollback`, and `tx-commit`; the optional `prereq`
  reference in `optional/`; `expected.json`, the single contract for page, notebooks,
  and harness (trial insertions with the constraint that must reject them, required
  keywords, table rows at the end of each transaction and after it);
  `schedules.json`, the schedule and lock results the harness re-derives; and
  `CONTRACTS.md`.
- `material/week7/checks/`: `py.setup.py` and `java.setup.java` (a fresh in-memory
  database for each check; a transaction-script runner that enforces the shape above
  and stops at the first SQLite error; the two-connection demonstrations' seed), and
  the ready-made demonstration cells `py.lock-demo.py`, `java.lock-demo.java`,
  `py.reader-demo.py`, and `java.reader-demo.java`.
  Design constraints found while drafting: the demonstrations need a real file, so each
  uses a small database in a temporary folder and deletes it after closing both
  connections (which Windows requires). In the first one T2's reads must run outside
  an explicit transaction, because in SQLite's default journal mode an open read
  transaction on T2 blocks T1's commit; the second one uses exactly that blocking on
  purpose. The busy timeout is one second.
- `tools/site_src/verify_week7.py` and `tools/verify_week7.sh`: every reference
  passes; each untouched stub and each listed wrong answer fails; schedule values are
  re-derived by a small simulator. Expected message `ALL WEEK 7 CHECKS PASSED`.
- `tools/site_src/recitation7-content.html`, `build_recitation7.py` (adapted from
  Recitation 6: SQL editors without language tabs, `data-web-only` figures, the
  Markdown conversion), and `verify_recitation7.py` (structure, no answer leaks,
  javac against the pinned jar; `--live` runs both kernels).
- Generated `site/recitation7.html`, `site/notebooks/recitation7-python.ipynb`, and
  `site/notebooks/recitation7-java.ipynb`: the notes, a starter and a check cell per
  SQL task, a prediction cell before each demonstration, Markdown answer cells, and no
  reference answers.
- Updates: `build_site.py` (build Recitation 7 instead of the placeholder),
  `site_layout.py` (title "E-R models & transactions"), the Home directory text,
  README inventory and description, AGENTS.md source map and counts (10 pages, 14
  notebooks, the new check command), the Recitation 7 line in `Intro.md` and
  `site/intro.html`, `test_notebook_format.py` (14 notebooks),
  `verify_notebooks.sh`, `check_site.py`, and `test_code_ui.cjs` (a Recitation 7
  block; Home has no reserved row left). `notes.css` gains the E-R figure styles, and
  `app.js` treats `BEGIN`, `COMMIT`, `ROLLBACK`, and `IMMEDIATE` as SQL keywords.
- Verification: rebuild, then every check listed in AGENTS. Java is checked by
  compilation and by one live IJava run; both two-connection cells are also run live.
  Desktop and mobile screenshots.
- No commit without authorization. `material/WeeklyContent.md` keeps the owner's
  uncommitted edits, untouched.

## 9. Decisions

1. **Coverage: E-R model + transactions + concurrency control.** The draft assumed
   only transactions before Tuesday. On 2026-12-06 the owner confirmed that the
   concurrency control lecture is finished before the session, so review C and
   the lock exercise (now Exercise 3) joined the core path (section 11). If a topic is
   in fact not taught in time, the matching parts move to optional practice; recovery,
   the remaining Week 7 topic, is already there.
2. **Core length: about 40 minutes.** 12 + 12 + 16 (sections 12 and 13). The first
   layout had five exercises of about 44 minutes, in line with Recitations 5 and 6
   (45), but on 2026-12-07 the owner found them too many for students, who work
   slowly, and asked for three. The three were first planned at 31 minutes; the owner
   then raised them to 40 so that students have enough time. Exercise 3, part 6 is
   marked "if you have time"; the optional practice is for students who finish early.
3. **Engine: SQLite again.** Python `sqlite3`; Java with the pinned sqlite-jdbc
   3.53.4.0 through IJava `%maven`, as decided for Recitation 6. The SQL tabs stay
   SQL-only, with no six-language solutions.
4. **Temporary database file: included.** Exercise 2, part 3 needs two connections,
   which SQLite only supports on a file. The notebook creates it in a temporary folder
   and deletes it when the cell ends.
5. **Optional practice B: included.** One more lock question (the upgrade deadlock)
   and the recovery question, offered for after that lecture, since this is the last
   recitation.
6. **E-R notation: Silberschatz, confirmed from the slides.** Rectangles in two
   parts, diamonds, arrows toward the "one" side, double lines for total
   participation, with a legend under the figure and the same facts listed in words
   for the notebooks.

## 10. Changes after reading the lecture slides (2026-12-06)

The owner supplied the ER slides (L6-2) and asked to proceed once they were confirmed
to follow Silberschatz. They do: the footnotes cite Chapter 6 of the 7th edition, and
the diagrams use its notation; only the opening company example comes from
Elmasri–Navathe. The E-R part was then aligned with the lecture:

1. **Redundant attributes** are what the lecture defines: an entity-set attribute
   that is another entity set's primary key beside a relationship set (slides 81–88).
   Exercise 1, part 4 of the draft became Exercise 2, part 1, which also explains why
   `major` is back in the Student table (combination, slides 114–121).
2. **Weak entity sets** (slides 73–78, 104–105) joined the review and Exercise 1,
   part 3, and the practice diagram gained the weak entity set `section`.
3. **`advisor` has total participation of student**, as in the lecture (every student
   has exactly one advisor), so the reference `CREATE TABLE Advisor` also needs
   `NOT NULL`, and the check tries `(4, NULL)`.
4. **The practice diagram gained `department` and `stud_dept`**, which carry the
   redundant-attribute lesson, and `Course` lost its `dept` column so that every
   table column comes from the diagram.
5. The notes name the relationship by what it allows ("each student has at most one
   advisor; an instructor may advise many"), because the slides use "one-to-many from
   student to instructor" (slide 58) and "many-to-one from student to instructor"
   (slide 67) for the same relationship. The materials use the slide 49 definition,
   under which it is many-to-one from student to instructor.

## 11. Changes after the owner confirmed concurrency control (2026-12-06)

Exercise numbers in this section are those of that day; section 12 renumbered them.

The owner confirmed that the concurrency control lecture is also finished before
Tuesday and asked to add the topic to Recitation 7. The lecture slides for
transactions and concurrency control were not available, so this part follows
Silberschatz, Chapter 18 (lock-S, lock-X, unlock; the two-phase locking protocol;
deadlock handling), as the rest of the course does. A notation check against the
slides is still open.

1. **Review C, "Concurrency control"** (about 5 minutes) joined the notes: lock
   modes with the compatibility table, two-phase locking and its guarantee, deadlock,
   and SQLite's one file-wide lock.
2. **Exercise 5, "Locks and two-phase locking"** (about 9 minutes) joined the core
   path: granted-or-waiting requests, S1 rewritten with two-phase locking, S3 as the
   schedule that an early unlock makes possible, a deadlock between two transfers,
   and, marked "if you have time", a second two-connection cell in which a reader
   blocks the writer's `COMMIT`.
3. **Optional practice B** shrank to the dirty read, a new upgrade-deadlock question,
   and recovery. S3 moved into Exercise 5, part 3, and the old two-phase locking
   item became Exercise 5, part 2.
4. **The core path is now about 44 minutes** (7 + 11 + 9 + 8 + 9) and the review about
   17 minutes, in line with Recitations 5 and 6.
5. **The judge gained a small lock engine**: it re-derives the compatibility cases,
   replays S1 under two-phase locking (where T2 waits and the executed order), checks
   that S3's early release is grantable but not two-phase, and traces the deadlock,
   the rollback of the victim, and its restart.

## 12. Changes after the owner asked for three exercises (2026-12-07)

Durations in this section are those of this step; section 13 raised them.

The owner found five core exercises too many for the session, because students work
slowly, and asked for three: keep the old Exercises 2, 3, and 5 and merge the content
of the old Exercises 1 and 4 where it fits ("Ex1到Ex5太多了，精简到3个Ex。你可以把删掉
的Ex内容融合一下，但是要考虑到学生做题速度偏慢"). Everything that was cut from the core
path is either merged into a kept exercise or moved to optional practice.

1. **Exercise 1, "From the diagram to tables" (about 10 minutes)** is the old
   Exercise 2 plus what writing the tables needs from the old Exercise 1. Part 1 now
   asks for the cardinality and key of `takes`, `advisor`, and `stud_dept` and for the
   weak entity set `section` with its schema; part 4 asks why the Student table has
   three address columns and no age column (the composite and derived attributes). The
   `min..max` question and the separate schemas-on-paper step were dropped, and the
   written question about the marks that say "exactly one" became part of "Explain
   your answer". The schema that results from combining advisor with student moved to
   optional practice A3(b).
2. **Exercise 2, "Transactions in SQLite" (about 9 minutes)** is the old Exercise 3,
   unchanged.
3. **Exercise 3, "Schedules and locks on paper" (about 12 minutes, plus 2 for the
   demonstration)** joins the old Exercises 4 and 5: S1 and S2 with their precedence
   graphs (3 + 1 min), S1 rewritten with two-phase locking (4 min), the deadlock
   (2 min), and, "if you have time", the reader-blocks-writer demonstration (2 min).
   "Why two phases" is now asked on S1 itself instead of on a third schedule: the
   early unlock is T1's right after r1(A), and the lock requested after it is T1's
   again before w1(A), which lets both transactions read A before either writes it.
   S3 moved to optional practice B5 as a plain precedence-graph question, and the
   granted-or-waiting cases moved to B7(a).
4. **The core path is about 31 minutes** (10 + 9 + 12) instead of 44. With about 17
   minutes of review and 10 of discussion, the session has room for slower students;
   the demonstration and the optional practice are for those who have time left.
5. **The judge** kept its compatibility, two-phase, deadlock, and upgrade-deadlock
   checks and gained `s1_early_release`: the lock events of S1 with the early releases
   are replayed, every request must be grantable, neither transaction may be
   two-phase, and the reads and writes must reproduce S1. `schedules.json` holds that
   data; `CONTRACTS.md` describes it. The builder's section ids, labels, prediction
   and answer cells, the notebook verifier, `check_site.py`, and `test_code_ui.cjs`
   follow the three exercises.

## 13. Timing adjustment (2026-12-07)

Later the same day the owner set the exercise durations to give students enough time
("改一下题目的时长，改成12 12 16，给他们充足的时间，改时间就好，其余不要动"): Exercise 1
12 minutes (3 + 2 + 5 + 2), Exercise 2 12 minutes (4 + 4 + 4), and Exercise 3 16 minutes
(4 + 1 + 5 + 3 + 3), plus the two-minute demonstration. The part times were scaled to
add up to the new totals; the content of the exercises is unchanged. The core path is
about 40 minutes.
