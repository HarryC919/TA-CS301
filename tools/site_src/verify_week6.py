#!/usr/bin/env python3
"""Check every Recitation 6 reference query against expected.json, and every starter against it too.

This judge is independent of the notebook helpers: it uses sqlite3 directly, so a
mistake in the helpers cannot hide a wrong reference answer (verify_recitation6.py
tests the helpers themselves).
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEEK = ROOT / 'material/week6'
SOL = WEEK / 'solutions'


def seed_parts():
    text = (WEEK / 'sql/seed.sql').read_text(encoding='utf-8')
    parts = re.split(r'^-- \[(base|takes-schema|takes-data)\]\n', text, flags=re.M)
    found = dict(zip(parts[1::2], parts[2::2]))
    if list(found) != ['base', 'takes-schema', 'takes-data']:
        raise SystemExit('seed.sql must contain the [base], [takes-schema], [takes-data] markers in order')
    return {key: value.strip() + '\n' for key, value in found.items()}


SEED = seed_parts()
CONTRACT = json.loads((SOL / 'expected.json').read_text(encoding='utf-8'))


def database(with_takes=True):
    db = sqlite3.connect(':memory:')
    db.execute('PRAGMA foreign_keys = ON')
    db.executescript(SEED['base'])
    if with_takes:
        db.executescript(SEED['takes-schema'] + SEED['takes-data'])
    return db


def judge(task, sql):
    """Return None if `sql` satisfies the contract for `task`, else a reason."""
    spec = CONTRACT[task]
    try:
        if spec.get('kind') == 'ddl':
            db = database(False)
            db.executescript(sql)
            db.executescript(SEED['takes-data'])
            key = [r[1] for r in sorted(db.execute('PRAGMA table_info(Takes)'), key=lambda r: r[5]) if r[5] > 0]
            if key != spec['primary_key']:
                return f'primary key {key}'
            for trial in spec['trials']:
                try:
                    db.execute('INSERT INTO Takes (sid, cid, grade) VALUES (?, ?, ?)', trial['row'])
                    outcome = None
                except sqlite3.IntegrityError as error:
                    outcome = str(error).upper()
                if (trial['rejected_by'] is None) != (outcome is None) or (
                        outcome and trial['rejected_by'] not in outcome):
                    return f"trial {trial['row']} gave {outcome}"
            return None
        if spec.get('kind') == 'dml':
            db = database()
            before = db.total_changes
            db.executescript(sql)
            rows = db.execute('SELECT sid, cid, grade FROM Takes ORDER BY sid, cid').fetchall()
            if db.total_changes - before != spec['changes']:
                return f'changed {db.total_changes - before} rows'
            return None if rows == [tuple(r) for r in spec['takes']] else f'Takes is {rows}'
        cursor = database().execute(sql)
        if cursor.description is None:
            return 'no result table'
        rows = cursor.fetchall()
    except sqlite3.Error as error:
        return f'SQLite error: {error}'
    code = ' '.join(re.sub(r'--[^\n]*', ' ', sql).upper().split())
    missing = [word for word in spec.get('requires', []) if word not in code]
    if missing:
        return f'missing {missing}'
    expected = [tuple(r) for r in spec['rows']]
    if spec['ordered']:
        return None if rows == expected else f'rows {rows}'
    return None if sorted(rows, key=repr) == sorted(expected, key=repr) else f'rows {rows}'


# Plausible wrong answers that each check must reject.
MUTANTS = {
    'e1-distinct': ["SELECT s.sname FROM Student s JOIN Takes t ON t.sid = s.sid JOIN Course c ON c.cid = t.cid WHERE c.dept = 'CS'"],
    'e1-except': ["SELECT cid FROM Course WHERE cid NOT IN (SELECT cid FROM Takes)"],
    'e1-notin': ["SELECT cid FROM Course EXCEPT SELECT cid FROM Takes"],
    'e2-ddl': [
        "CREATE TABLE Takes (sid INTEGER REFERENCES Student (sid), cid TEXT REFERENCES Course (cid), grade TEXT, PRIMARY KEY (sid, cid))",
        "CREATE TABLE Takes (sid INTEGER REFERENCES Student (sid), cid TEXT, grade TEXT CHECK (grade IN ('A','B','C','D','F')), PRIMARY KEY (sid, cid))",
        "CREATE TABLE Takes (sid INTEGER REFERENCES Student (sid), cid TEXT REFERENCES Course (cid), grade TEXT NOT NULL CHECK (grade IN ('A','B','C','D','F')), PRIMARY KEY (sid, cid))",
        "CREATE TABLE Takes (sid INTEGER REFERENCES Student (sid), cid TEXT REFERENCES Course (cid), grade TEXT CHECK (grade IN ('A','B','C','D','F')), UNIQUE (sid, cid))",
    ],
    'e2-dml': [
        "UPDATE Takes SET grade = 'A' WHERE sid = 3; DELETE FROM Takes WHERE sid = 5 AND cid = 'MA201'",
        "UPDATE Takes SET grade = 'A' WHERE sid = 3 AND cid = 'CS201'; DELETE FROM Takes WHERE cid = 'MA201'",
    ],
    'q1': ["SELECT title, credits FROM Course WHERE dept = 'CS' ORDER BY credits DESC, title DESC"],
    'q3': ["SELECT s.sid, s.sname, COUNT(t.cid) FROM Student s JOIN Takes t ON t.sid = s.sid GROUP BY s.sid, s.sname ORDER BY s.sid"],
    'q4': ["SELECT c.dept, COUNT(*), COUNT(DISTINCT t.sid) FROM Takes t JOIN Course c ON c.cid = t.cid GROUP BY c.dept HAVING COUNT(*) >= 4"],
    'q6': [
        "WITH p AS (SELECT s.sid, s.sname, COUNT(*) AS n FROM Student s JOIN Takes t ON t.sid = s.sid GROUP BY s.sid, s.sname) "
        "SELECT sname, n FROM p WHERE n > (SELECT AVG(n) FROM p) ORDER BY sid",
        "SELECT s.sname, COUNT(t.cid) FROM Student s LEFT JOIN Takes t ON t.sid = s.sid GROUP BY s.sid, s.sname "
        "HAVING COUNT(t.cid) > 10.0 / 6 ORDER BY s.sid",
    ],
}


# Reference-only answers (optional practice and the exit check) have no starter or notebook check.
REFERENCE_ONLY = {
    'o1': [('Ana', 3.67), ('Ben', 3.43), ('Chen', 3.0), ('Dana', 2.0), ('Eli', 3.0)],
    'o2': [('Ana', 'Ben'), ('Ana', 'Chen'), ('Ana', 'Dana'), ('Ben', 'Dana'), ('Ben', 'Eli'), ('Chen', 'Dana')],
    'o3': [('CS101', 3), ('MA101', 3)],
    'o4': [('Ana',), ('Chen',), ('Dana',), ('Fay',)],
    'exit': [('CS101',), ('CS201',), ('PH101',)],
}
TRAPS = {  # the wrong forms the optional answers and exit check discuss
    "SELECT sname FROM Student WHERE major NOT IN (SELECT major FROM Student WHERE sid >= 5)": [],
    "SELECT DISTINCT t.cid FROM Takes t JOIN Student s ON s.sid = t.sid WHERE s.major <> 'Math' ORDER BY t.cid":
        [('CS101',), ('CS201',), ('MA101',)],
    "SELECT * FROM Takes WHERE grade <> 'A'": 6,
}


def main():
    failures = 0
    for task, expected in REFERENCE_ONLY.items():
        rows = database().execute((SOL / 'optional' / f'{task}.solution.sql').read_text(encoding='utf-8')).fetchall()
        failures += rows != expected
        print(f"{'PASS' if rows == expected else 'FAIL'} week6 {task} reference" + ('' if rows == expected else f': {rows}'))
    for sql, expected in TRAPS.items():
        rows = database().execute(sql).fetchall()
        actual = len(rows) if isinstance(expected, int) else rows
        failures += actual != expected
        print(f"{'PASS' if actual == expected else 'FAIL'} week6 discussed trap gives {expected!r}")
    for task, wrong in MUTANTS.items():
        for sql in wrong:
            reason = judge(task, sql)
            failures += reason is None
            print(f"{'PASS' if reason else 'FAIL'} week6 {task} rejects a wrong answer" + (f' ({reason})' if reason else ''))
    tasks = sorted(path.name.removesuffix('.solution.sql') for path in SOL.glob('*.solution.sql'))
    if sorted(CONTRACT) != tasks or sorted(p.name.removesuffix('.stub.sql') for p in SOL.glob('*.stub.sql')) != tasks:
        print('FAIL contract, solution, and stub task lists differ')
        return 1
    for task in tasks:
        for kind in ('solution', 'stub'):
            reason = judge(task, (SOL / f'{task}.{kind}.sql').read_text(encoding='utf-8'))
            ok = (reason is None) == (kind == 'solution')
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'} week6 {task} {kind}"
                  + (' passes' if kind == 'solution' else f' fails as expected ({reason})') if ok
                  else f"FAIL week6 {task} {kind}: {reason or 'starter passed its own check'}")
    print(f'SQLite {sqlite3.sqlite_version}')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
