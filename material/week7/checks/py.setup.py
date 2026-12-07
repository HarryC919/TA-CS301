# Setup: run this cell first (and again after restarting the kernel).
# Every check, and every run of the scratch cell, starts from a fresh in-memory copy
# of the practice database, so nothing you run can damage later exercises.
import re
import sqlite3

SEED = """{{SEED}}"""

# The two two-connection cells (Exercise 2, part 3; Exercise 3, part 6) build this
# one-table database in a temporary file.
ACCOUNT_SEED = """{{ACCOUNT}}"""

# What each check expects. For a CREATE TABLE: the key and the insertions to try
# (row, rejected by, printed). For a transaction: the watched table just before the
# COMMIT or ROLLBACK, and after it.
ADVISOR = {{ADVISOR}}

PHONE = {{PHONE}}

TX_ROLLBACK = {{TX_ROLLBACK}}

TX_COMMIT = {{TX_COMMIT}}


def fresh():
    """Return a new in-memory practice database with foreign keys enforced."""
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SEED)
    return db


def statements(script):
    """Split a script into statements, skipping comments and semicolons inside strings."""
    result, current, i = [], [], 0
    while i < len(script):
        if script.startswith("--", i):
            j = script.find("\n", i)
            i = len(script) if j < 0 else j
        elif script.startswith("/*", i):
            j = script.find("*/", i + 2)
            i = len(script) if j < 0 else j + 2
        elif script[i] == "'":
            j = i + 1
            while j < len(script) and not (script[j] == "'" and not script.startswith("''", j)):
                j += 2 if script.startswith("''", j) else 1
            current.append(script[i:j + 1])
            i = j + 1
        elif script[i] == ";":
            if "".join(current).strip():
                result.append("".join(current).strip())
            current = []
            i += 1
        else:
            current.append(script[i])
            i += 1
    if "".join(current).strip():
        result.append("".join(current).strip())
    return result


def _code(statement):
    """The statement without comments, in upper case."""
    return " ".join(re.sub(r"--[^\n]*", " ", statement).upper().split())


def _kind(statement):
    code = _code(statement)
    return code.split()[0] if code else ""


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


def _show(cursor):
    """Print the result of a SELECT; other statements print nothing."""
    if cursor.description is not None:
        _print_table([d[0] for d in cursor.description], cursor.fetchall())


def _table(db, name, columns):
    cursor = db.execute(f"SELECT {', '.join(columns)} FROM {name} ORDER BY {', '.join(columns)}")
    return cursor.fetchall()


def run(script):
    """Run the statements of a script, in order, on a fresh database.

    Prints every SELECT. Stops at the first SQLite error and reports it.
    """
    db = fresh()
    try:
        for step in statements(script):
            _show(db.execute(step))
    except sqlite3.Error as error:
        print(f"SQLite rejected a statement: {error}")
    finally:
        db.close()


def check_ddl(ddl, spec):
    """Run your CREATE TABLE on a fresh database, check the key, then try some insertions."""
    table = spec["table"]
    db = fresh()
    try:
        try:
            db.executescript(ddl)
        except sqlite3.Error as error:
            raise AssertionError(f"SQLite rejected your CREATE TABLE: {error}") from None
        info = db.execute(f"PRAGMA table_info({table})").fetchall()
        assert info, f"Not yet: there is no table named {table}. Write its CREATE TABLE."
        key = [row[1] for row in sorted(info, key=lambda row: row[5]) if row[5] > 0]
        assert key == spec["primary_key"], (f"Not yet: the primary key of {table} should be "
                                            f"{tuple(spec['primary_key'])}, found {tuple(key)}.")
        for row, rejected_by, shown in spec["trials"]:
            try:
                db.execute(f"INSERT INTO {table} ({', '.join(spec['columns'])}) "
                           f"VALUES ({', '.join('?' * len(row))})", row)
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
    print(spec["ok"])


def run_transaction(script, table, columns):
    """Run one transaction script on a fresh database.

    The script starts with BEGIN and contains exactly one COMMIT or ROLLBACK; only
    SELECT statements may follow it. Prints every SELECT and stops at the first
    SQLite error. Returns (at_end, after): the rows of `table` just before the
    COMMIT or ROLLBACK, and after it.
    """
    steps = statements(script)
    kinds = [_kind(step) for step in steps]
    assert steps, "Not yet: no statements. Write your transaction inside the string."
    assert kinds[0] == "BEGIN", "Not yet: a transaction script must start with BEGIN."
    ends = [i for i, kind in enumerate(kinds) if kind in ("COMMIT", "ROLLBACK")]
    assert len(ends) == 1, "Not yet: a transaction script needs exactly one COMMIT or ROLLBACK."
    end = ends[0]
    assert all(kind not in ("BEGIN", "END") for kind in kinds[1:]), "Not yet: one BEGIN per transaction script."
    assert all(kind == "SELECT" for kind in kinds[end + 1:]), \
        "Not yet: after the COMMIT or ROLLBACK, only SELECT statements are allowed."
    db = fresh()
    try:
        for step in steps[:end]:
            _show(db.execute(step))
        at_end = _table(db, table, columns)
        db.execute(steps[end])
        for step in steps[end + 1:]:
            _show(db.execute(step))
        return at_end, _table(db, table, columns)
    except sqlite3.Error as error:
        raise AssertionError(f"SQLite rejected a statement: {error}") from None
    finally:
        db.close()


def check_transaction(script, spec):
    """Run the script and compare the watched table before and after the COMMIT/ROLLBACK."""
    code = " ".join(_code(step) for step in statements(script))
    for word in spec["requires"]:
        assert word in code, f"Not yet: this task asks you to use {word}."
    at_end, after = run_transaction(script, spec["table"], spec["columns"])
    expected_at_end = [tuple(row) for row in spec["at_end"]]
    expected_after = [tuple(row) for row in spec["after"]]
    assert at_end == expected_at_end, ("Not yet: just before the COMMIT or ROLLBACK, "
                                       f"{spec['table']} should be\n  {expected_at_end}\nbut was\n  {at_end}")
    assert after == expected_after, (f"Not yet: after the transaction, {spec['table']} should be\n  "
                                     f"{expected_after}\nbut was\n  {after}")
    print(spec["ok"])


print("Practice database ready: Student (6 rows), Course (5 rows), Takes (10 rows), "
      "Instructor (4 rows), Account (3 rows).")
