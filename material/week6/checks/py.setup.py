# Setup: run this cell first (and again after restarting the kernel).
# Every show(...) and check(...) builds a fresh in-memory copy of the practice
# database, so nothing you run can damage the data used by later exercises.
# The seed below includes the CREATE TABLE for Takes: try Exercise 2 before reading it.
import re
import sqlite3

SEED_BASE = """{{SEED_BASE}}"""

SEED_TAKES_SCHEMA = """{{SEED_TAKES_SCHEMA}}"""

SEED_TAKES_DATA = """{{SEED_TAKES_DATA}}"""

# Exercise 2 check data: the expected key and the insertions to try (row, rejected by, printed).
TAKES_PRIMARY_KEY = {{TAKES_PRIMARY_KEY}}
TAKES_TRIALS = {{TAKES_TRIALS}}


def fresh_db(with_takes=True):
    """Return a new in-memory practice database with foreign keys enforced."""
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SEED_BASE)
    if with_takes:
        db.executescript(SEED_TAKES_SCHEMA + SEED_TAKES_DATA)
    return db


def _text(value):
    return "NULL" if value is None else str(value)


def _print_table(columns, rows):
    cells = [[_text(v) for v in row] for row in rows]
    widths = [max([len(c)] + [len(row[i]) for row in cells]) for i, c in enumerate(columns)]
    line = lambda values: " | ".join(v.ljust(w) for v, w in zip(values, widths)).rstrip()
    print(line(columns))
    print("-+-".join("-" * w for w in widths))
    for row in cells:
        print(line(row))
    print(f"({len(rows)} row{'s' if len(rows) != 1 else ''})")


def _run_query(sql):
    db = fresh_db()
    try:
        cursor = db.execute(sql)
        if cursor.description is None:
            raise AssertionError("No result table: write one SELECT statement "
                                 "(the starter contains only comments).")
        return [d[0] for d in cursor.description], cursor.fetchall()
    except sqlite3.Error as error:
        raise AssertionError(f"SQLite rejected the query: {error}") from None
    finally:
        db.close()


def show(sql):
    """Run one SELECT statement on a fresh database and print its result."""
    try:
        columns, rows = _run_query(sql)
    except AssertionError as problem:
        print(problem)
        return
    _print_table(columns, rows)


def check(sql, expected, ordered=False, requires=()):
    """Compare a query's rows with the expected rows (in order if ordered=True)."""
    columns, rows = _run_query(sql)
    _print_table(columns, rows)
    code = " ".join(re.sub(r"--[^\n]*", " ", sql).upper().split())
    for word in requires:
        assert word in code, f"Not yet: this task asks you to use {word}."
    expected = [tuple(row) for row in expected]
    if ordered:
        assert rows == expected, (f"Not yet: expected these rows in this order:\n  {expected}"
                                  if sorted(rows, key=repr) != sorted(expected, key=repr)
                                  else "The rows are right, but the order is not: check ORDER BY.")
    else:
        assert sorted(rows, key=repr) == sorted(expected, key=repr), \
            f"Not yet: expected these rows (any order, duplicates count):\n  {expected}"
    print("OK: matches the expected rows.")


def check_takes_ddl(ddl, primary_key=TAKES_PRIMARY_KEY, trials=TAKES_TRIALS):
    """Build Student and Course, run your CREATE TABLE, then try some insertions."""
    db = fresh_db(with_takes=False)
    try:
        try:
            db.executescript(ddl)
        except sqlite3.Error as error:
            raise AssertionError(f"SQLite rejected your CREATE TABLE: {error}") from None
        try:
            db.executescript(SEED_TAKES_DATA)
        except sqlite3.Error as error:
            raise AssertionError("The ten sample enrollments (one has a NULL grade) must all "
                                 f"be accepted, but SQLite said: {error}") from None
        key = [r[1] for r in sorted(db.execute("PRAGMA table_info(Takes)"), key=lambda r: r[5]) if r[5] > 0]
        assert key == list(primary_key), f"Not yet: the primary key should be {tuple(primary_key)}, found {tuple(key)}."
        for row, rejected_by, shown in trials:
            try:
                db.execute("INSERT INTO Takes (sid, cid, grade) VALUES (?, ?, ?)", row)
                outcome = None
            except sqlite3.IntegrityError as error:
                outcome = str(error)
            if shown:
                print(f"INSERT {tuple(row)}: " + ("accepted" if outcome is None else f"rejected ({outcome})"))
            if rejected_by is None:
                assert outcome is None, f"Not yet: {tuple(row)} should be accepted."
            else:
                assert outcome is not None and rejected_by in outcome.upper(), \
                    f"Not yet: {tuple(row)} should be rejected by a {rejected_by} constraint."
    finally:
        db.close()
    print("OK: keys and constraints behave as required.")


def check_takes_dml(sql, expected_takes, changes):
    """Run your UPDATE/DELETE statements, then compare the whole Takes table."""
    db = fresh_db()
    try:
        before = db.total_changes
        try:
            db.executescript(sql)
        except sqlite3.Error as error:
            raise AssertionError(f"SQLite rejected a statement: {error}") from None
        changed = db.total_changes - before
        cursor = db.execute("SELECT sid, cid, grade FROM Takes ORDER BY sid, cid")
        rows = cursor.fetchall()
        _print_table([d[0] for d in cursor.description], rows)
    finally:
        db.close()
    assert changed == changes, (f"Not yet: your statements changed {changed} row(s); exactly {changes} "
                                "should change. Check each WHERE clause.")
    assert rows == [tuple(r) for r in expected_takes], "Not yet: Takes does not have the expected rows."
    print("OK: Takes has exactly the expected rows.")


print("Practice database ready: Student (6 rows), Course (5 rows), Takes (10 rows).")
