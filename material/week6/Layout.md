# Recitation 6 — From Relational Algebra to SQL

Status: approved layout (2026-11-30, "Looks good, continue"); materials built from it.
The three open questions in section 9 were not answered, so their defaults were kept.

This session covers the SQL lecture(s) delivered before Tuesday, with a short recap
of relational algebra, which Recitation 5 practiced (its relational algebra part was
restored on 2026-11-24 because lectures had moved faster than expected). The entity-relationship model is taught
later in Week 6 and is left for Recitation 7. The session is mostly hands-on SQL.

Decisions already made (2026-11-30):

- Coverage: a short relational-algebra-to-SQL bridge, then SQL practice. No ER model.
- SQL scope through `GROUP BY`: DDL with keys, foreign keys, and `CHECK`;
  `INSERT`/`UPDATE`/`DELETE`; `SELECT`/`WHERE`/`ORDER BY`; inner and `LEFT` joins;
  `GROUP BY`/`HAVING`; simple subqueries (`IN`, `NOT EXISTS`); NULL behavior.
- Engine: SQLite inside the Python and Java notebooks (Python `sqlite3`; Java uses a
  pinned Xerial `sqlite-jdbc` loaded through IJava `%maven`), following
  `docs/planning/sql-notebook-recommendation.md`. The website shows and copies SQL
  but does not run it.
- Code tabs: SQL only. No six-language solutions; one SQLite harness checks the
  reference queries.

## 1. Scope and learning goals

Students should be able to:

- Translate a selection–projection–join expression into SQL, and explain why SQL
  needs `DISTINCT` where relational algebra does not (bags versus sets).
- Write a `CREATE TABLE` with a composite primary key, foreign keys, and a `CHECK`
  constraint, and predict which insertions the DBMS rejects and why.
- Write queries with filtering, ordering, inner and outer joins, grouping with
  `HAVING`, and a `NOT EXISTS` subquery.
- Explain SQL's three-valued logic: why `grade = NULL` matches nothing, why
  `grade <> 'A'` skips NULL grades, and why `COUNT(*)` and `COUNT(col)` differ after
  a `LEFT JOIN`.
- Express "has no …" with `NOT EXISTS` (or `EXCEPT`) and explain why a `<>` filter
  gives the wrong answer, the same lesson as set difference in relational algebra.

Prerequisites: Recitation 5's database vocabulary (schema, instance, DDL, DML) and
the Week 5 relational algebra lecture. Students need the CS301 notebook environment
from Recitation 0; the Java notebook also needs internet access once to download the
JDBC driver.

## 2. Proposed page order

1. **Overview:** scope, goals, prerequisites, suggested session path, how to run SQL.
2. **Review A — Relational algebra in one table** (operators and their SQL form).
3. **Review B — SQL essentials** (clause order and evaluation order, joins,
   grouping, NULL).
4. **The practice database** (schema and full instance, so every result can be
   checked by hand).
5. **Core practice:** four exercises, about 40 minutes.
6. **Optional practice.**
7. **Discussion and exit check.**

One page with direct anchors, as in Recitations 1–5. No Extra section this week.

## 3. Concept review — approximately 12 minutes

### A. Relational algebra (about 5 minutes)

- A relation is a set of tuples; a schema names its attributes; keys and foreign keys.
- Operators with their SQL counterpart: σ → `WHERE`, π → `SELECT` list (plus
  `DISTINCT`), × → `FROM R, S`, ⋈ → `JOIN … ON`, ∪ / − / ∩ → `UNION` / `EXCEPT` /
  `INTERSECT`, ρ → `AS`.
- One worked example: `π_sname(Student ⋈ Takes ⋈ σ_dept='CS'(Course))` written as a
  three-table join.
- Sets versus bags: SQL keeps duplicates unless told otherwise.

### B. SQL essentials (about 7 minutes)

- DDL: `CREATE TABLE`, `PRIMARY KEY`, `FOREIGN KEY … REFERENCES`, `NOT NULL`,
  `CHECK`, `DROP TABLE`. DML: `INSERT`, `UPDATE … SET … WHERE`, `DELETE … WHERE`.
- Written order `SELECT … FROM … WHERE … GROUP BY … HAVING … ORDER BY` versus
  logical order `FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY`; this explains
  why `WHERE` cannot use an aggregate.
- Inner join versus `LEFT JOIN` (unmatched left rows padded with NULL).
- Aggregates: `COUNT(*)`, `COUNT(col)`, `SUM`, `AVG`, `MIN`, `MAX`; every non-aggregated
  `SELECT` column must appear in `GROUP BY`.
- NULL and three-valued logic: comparisons with NULL are *unknown*, `WHERE` keeps
  only *true* rows, test with `IS NULL`. Aggregates other than `COUNT(*)` skip NULL.
- Row order is not guaranteed without `ORDER BY`.
- SQLite notes (one callout): foreign keys need `PRAGMA foreign_keys = ON`; types
  are flexible; other DBMSs may differ in small ways.

## 4. The practice database

Same three tables as Recitation 5's Exercise 1, now with real data. Every result
below was computed with SQLite 3.45.3 during drafting and will be rechecked by the
harness.

- `Student(sid PK, sname NOT NULL, major)` — 1 Ana CS, 2 Ben Math, 3 Chen CS,
  4 Dana Physics, 5 Eli Math, 6 Fay NULL (undeclared; takes no course).
- `Course(cid PK, title, dept, credits CHECK > 0)` — CS101 Intro to Programming
  CS 4, CS201 Data Structures CS 4, MA101 Calculus MATH 4, MA201 Linear Algebra
  MATH 3, PH101 Mechanics PHYS 3 (nobody takes it).
- `Takes(sid FK, cid FK, grade, PK (sid, cid))`, grade in A–F or NULL
  (in progress): 1 CS101 A, 1 CS201 B, 1 MA101 A, 2 MA101 B, 2 MA201 A,
  3 CS101 B, 3 CS201 NULL, 4 CS101 C, 4 MA101 C, 5 MA201 B.

The instance deliberately contains a student with no enrollments (Fay), a course
with no enrollments (PH101), a NULL grade, a NULL major, and a student who took
both CS and non-CS courses (Ana, Dana), so that the common mistakes produce visibly
wrong results.

## 5. Core practice — approximately 40 minutes

Students write SQL; each exercise starts from a fresh copy of the database, so
earlier changes never affect later results. In the notebooks, each query goes into
a code cell as a string, a helper prints the result as a table, and a self-check
compares it with the expected rows (as a multiset, or in order when the question
asks for an order). The website shows one SQL editor per task.

### Exercise 1. Relational algebra to SQL — 5 minutes (written + run)

1. Translate `π_sname(Student ⋈ Takes ⋈ σ_dept='CS'(Course))` into SQL and run it.
   *Without `DISTINCT`: Ana, Ana, Chen, Chen, Dana. With it: Ana, Chen, Dana.*
   Explain the difference.
2. Translate `π_cid(Course) − π_cid(Takes)` (courses nobody takes) using `EXCEPT`
   and, separately, `NOT IN`. *Result: PH101.*

- Hint: SQL's `SELECT` list is π; π removes duplicates, `SELECT` does not.

### Exercise 2. Define and change the data — 8 minutes (coding)

1. `Student` and `Course` DDL are given. Write `CREATE TABLE Takes` with the composite
   primary key, both foreign keys, and the grade `CHECK` (NULL allowed).
2. Predict, then run, four insertions:
   `(7, 'CS101', 'A')` → rejected, foreign key (no student 7);
   `(1, 'CS101', 'B')` → rejected, duplicate primary key;
   `(2, 'PH101', 'E')` → rejected, `CHECK`;
   `(2, 'PH101', NULL)` → accepted (NULL passes a `CHECK`, because unknown is not false).
3. Write two changes: Chen finishes CS201 with an A (`UPDATE`); Eli drops MA201
   (`DELETE`). Self-check compares the whole `Takes` table afterwards and warns if
   an `UPDATE`/`DELETE` without `WHERE` changed more than one row.

- Written (Markdown cell): why does the fourth insertion succeed?
- Hint: a `CHECK` rejects a row only when its condition is *false*.

### Exercise 3. Query ladder — 20 minutes (coding)

Five queries in increasing difficulty; reference results verified on the instance.

| # | Question | Skills | Expected result |
| --- | --- | --- | --- |
| Q1 | Title and credits of CS courses, most credits first, ties by title | `WHERE`, `ORDER BY` | Data Structures 4, Intro to Programming 4 |
| Q2 | Name and grade of every student who took CS101, by name | inner join | Ana A, Chen B, Dana C |
| Q3 | Every student's sid, name, and number of courses taken, including students with none, by sid | `LEFT JOIN`, `GROUP BY`, `COUNT(col)` | Ana 3, Ben 2, Chen 2, Dana 2, Eli 1, Fay 0 |
| Q4 | For each department with at least 4 distinct students, the number of enrollments and of distinct students | join, `GROUP BY`, `HAVING`, `COUNT(DISTINCT)` | MATH 5, 4 |
| Q5 | Names of students who took no CS course, by name | `NOT EXISTS` (or `NOT IN` / `EXCEPT`) | Ben, Eli, Fay |

- Staged hints per query (e.g., Q3: "which join keeps Fay?"; Q4: "is the condition
  about one row or about a group?"; Q5: "first find who *did* take a CS course").
- Reference explanations give one accepted query plus a sentence on why it is
  correct; Q5 shows two equivalent forms and links back to set difference.

### Exercise 4. Diagnose and fix — 7 minutes (debugging + written)

Each buggy query runs (or fails) in the notebook; students explain the bug in one
sentence and submit a fixed query that the self-check accepts.

1. In-progress enrollments with `WHERE grade = NULL` → empty result; fix with
   `IS NULL` (expected: 3, CS201).
2. Q3 written with `COUNT(*)` → Fay shows 1 instead of 0; fix with `COUNT(t.cid)`.
3. Q5 written as a join with `WHERE c.dept <> 'CS'` → Ana, Ben, Dana, Eli: wrongly
   includes Ana and Dana (who also took CS) and misses Fay (who took nothing).
4. "Majors with more than one student" written with `WHERE COUNT(*) > 1` → error;
   fix with `HAVING` (expected: CS 2, Math 2; Fay's NULL major forms its own group of 1).
5. Predict only: how many rows does `SELECT * FROM Takes WHERE grade <> 'A'` return?
   (6, not 7: the NULL grade is unknown, not "not A".)

## 6. Optional practice

1. Credit-weighted GPA per student over graded courses using `CASE` (A = 4 … F = 0).
2. Self-join: pairs of different students who took a common course, each pair once.
3. The course(s) with the most enrollments, correct even with ties (subquery with
   `MAX`, not `LIMIT 1`).
4. Why does `NOT IN (subquery)` return no rows when the subquery contains a NULL,
   while `NOT EXISTS` behaves as expected? Small example on `Student.major`.

Collapsed reference answers on the page; notebooks give the expected rows only.

## 7. Discussion, feedback, and exit check

About 10 minutes: compare the `<>` attempt in Exercise 4 with set difference in
relational algebra; discuss which instance rows exposed each bug (Fay, PH101, the
NULL grade). Feedback path: staged hints, self-checks against expected rows, and
collapsed reference explanations.

Exit check: "Write the query 'courses that no Math major has taken', and name one
row in today's data that a `<>`-based attempt would get wrong."

## 8. Next stage after approval

- `material/week6/sql/seed.sql` (canonical schema and data),
  `material/week6/solutions/` with reference queries and a contract file listing
  each task's expected rows and whether order matters.
- `tools/verify_week6.sh`: loads the seed into in-memory SQLite, runs every
  reference query and checks its expected rows, checks the constraint predictions
  in Exercise 2, and checks that each empty stub fails. Expected message
  `ALL WEEK 6 SQL CHECKS PASSED`.
- `tools/site_src/recitation6-content.html` and `build_recitation6.py`, reusing the
  existing editor/tab helpers with a single SQL tab and lexical SQL highlighting
  (if the highlighter has no SQL rules yet, add keyword/string/comment rules only).
- Python and Java notebooks generated from the same prose: a setup cell that builds
  a fresh in-memory database from the embedded seed (no file paths, no locking;
  rerunning it is the reset), `show(sql)` and `check(task, sql)` helpers, written
  answers in Markdown cells, and no reference queries. Java pins one `sqlite-jdbc`
  version, tested in IJava before release.
- Update `site_layout.py`, Home directory and `.hero-slots` badges, README inventory,
  AGENTS source map and counts (Recitation 6 no longer a placeholder),
  `test_notebook_format.py`, `verify_notebooks.sh`, and `test_code_ui.cjs`; mark the
  planning note as implemented for this session.
- Rebuild, run all AGENTS checks, desktop/mobile screenshots. No commit without
  your authorization.

## 9. Decisions

1. **Core length:** about 40 minutes (5 + 8 + 20 + 7), with all five Exercise 4 items
   (default kept).
2. **Subqueries:** Q5 is checked by its rows only, so `NOT EXISTS`, `NOT IN`, and
   `EXCEPT` all pass; the reference uses `NOT EXISTS` and shows `NOT IN` as well.
3. **Java notebook:** shipped, with sqlite-jdbc 3.53.4.0 (about 12 MB, downloaded once
   by `%maven`) and tested live in IJava.
4. **Known disclosure:** the setup cell and the page's seed listing necessarily contain
   the `CREATE TABLE Takes` that Exercise 2 asks for; both say so.
5. **WITH added (2026-11-30, owner request after the first commit):** the SQL essentials
   review gains a short section on `WITH` (common table expressions) with a
   department-credits example that overlaps no exercise. Exercise 3 gains Q6, "students
   with more courses than the average student" (expected Ana 3, Ben 2, Chen 2, Dana 2),
   which must use `WITH` and reuses the named Q3 counts twice; an inner join drops Fay,
   raises the average to 2, and leaves only Ana. Exercise 3 grows to about 25 minutes,
   so the core is now about 45 minutes. Optional practice 3 now asks for `WITH`.
6. **Recitation 5 keeps relational algebra (2026-11-30):** the owner's revert of the
   shortened Recitation 5 (8d85c66) was merged, so Recitation 5 practices relational
   algebra. Recitation 6's relational algebra section is now worded as a recap of
   Recitation 5, its prerequisites no longer cite Recitation 5 for DDL/DML vocabulary,
   and the practice database is described as Recitation 5's tables with a credits
   column and new data.
