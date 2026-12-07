#!/usr/bin/env python3
"""Check every Recitation 7 reference against expected.json and schedules.json, and every starter against them too.

This judge is independent of the notebook helpers: it uses sqlite3 directly, so a
mistake in the helpers cannot hide a wrong reference answer (verify_recitation7.py
tests the helpers themselves).
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEEK = ROOT / 'material/week7'
SOL = WEEK / 'solutions'
PAGE = ROOT / 'site/recitation7.html'
SEED = (WEEK / 'sql/seed.sql').read_text(encoding='utf-8')
CONTRACT = json.loads((SOL / 'expected.json').read_text(encoding='utf-8'))
SCHEDULES = json.loads((SOL / 'schedules.json').read_text(encoding='utf-8'))


def database():
    db = sqlite3.connect(':memory:', isolation_level=None)
    db.execute('PRAGMA foreign_keys = ON')
    db.executescript(SEED)
    return db


def statements(script):
    """Split a script into statements; the references keep semicolons out of strings."""
    code = re.sub(r'--[^\n]*', '', script)
    return [part.strip() for part in code.split(';') if part.strip()]


def code_without_comments(sql):
    return ' '.join(re.sub(r'--[^\n]*', ' ', sql).upper().split())


def judge(task, sql):
    """Return None if `sql` satisfies the contract for `task`, else a reason."""
    spec = CONTRACT[task]
    try:
        if spec['kind'] == 'ddl':
            db = database()
            db.executescript(sql)
            info = db.execute(f"PRAGMA table_info({spec['table']})").fetchall()
            if not info:
                return f"no table {spec['table']}"
            key = [row[1] for row in sorted(info, key=lambda row: row[5]) if row[5] > 0]
            if key != spec['primary_key']:
                return f'primary key {key}'
            for trial in spec['trials']:
                try:
                    marks = ', '.join('?' * len(spec['columns']))
                    db.execute(f"INSERT INTO {spec['table']} ({', '.join(spec['columns'])}) VALUES ({marks})",
                               trial['row'])
                    outcome = None
                except sqlite3.IntegrityError as error:
                    outcome = str(error).upper()
                if (trial['rejected_by'] is None) != (outcome is None) or (
                        outcome and trial['rejected_by'] not in outcome):
                    return f"trial {trial['row']} gave {outcome}"
            return None
        steps = statements(sql)
        kinds = [step.split()[0].upper() for step in steps]
        ends = [i for i, kind in enumerate(kinds) if kind in ('COMMIT', 'ROLLBACK')]
        if (not steps or kinds[0] != 'BEGIN' or len(ends) != 1
                or any(kind in ('BEGIN', 'END') for kind in kinds[1:])
                or any(kind != 'SELECT' for kind in kinds[ends[0] + 1:])):
            return 'not one BEGIN ... COMMIT/ROLLBACK transaction with only SELECT after it'
        missing = [word for word in spec['requires'] if word not in code_without_comments(sql)]
        if missing:
            return f'missing {missing}'
        db = database()
        end = ends[0]
        columns = ', '.join(spec['columns'])
        for step in steps[:end]:
            db.execute(step)
        at_end = db.execute(f"SELECT {columns} FROM {spec['table']} ORDER BY {columns}").fetchall()
        db.execute(steps[end])
        for step in steps[end + 1:]:
            db.execute(step)
        after = db.execute(f"SELECT {columns} FROM {spec['table']} ORDER BY {columns}").fetchall()
        if at_end != [tuple(row) for row in spec['at_end']]:
            return f'before the COMMIT/ROLLBACK the table is {at_end}'
        if after != [tuple(row) for row in spec['after']]:
            return f'after the transaction the table is {after}'
        return None
    except sqlite3.Error as error:
        return f'SQLite error: {error}'


# Plausible wrong answers that each check must reject.
MUTANTS = {
    'advisor': [
        # the key on the wrong side
        "CREATE TABLE Advisor (sid INTEGER REFERENCES Student (sid), iid INTEGER PRIMARY KEY REFERENCES Instructor (iid))",
        # the right key, but a student may have no advisor
        "CREATE TABLE Advisor (sid INTEGER PRIMARY KEY REFERENCES Student (sid), iid INTEGER REFERENCES Instructor (iid))",
        # no key
        "CREATE TABLE Advisor (sid INTEGER REFERENCES Student (sid), iid INTEGER NOT NULL REFERENCES Instructor (iid))",
        # UNIQUE where the diagram asks for the primary key
        "CREATE TABLE Advisor (sid INTEGER UNIQUE REFERENCES Student (sid), iid INTEGER NOT NULL REFERENCES Instructor (iid))",
        # no foreign keys: (3, 9) would be accepted
        "CREATE TABLE Advisor (sid INTEGER PRIMARY KEY, iid INTEGER NOT NULL)",
    ],
    'phone': [
        "CREATE TABLE StudentPhone (sid INTEGER PRIMARY KEY REFERENCES Student (sid), phone TEXT NOT NULL)",
        "CREATE TABLE StudentPhone (sid INTEGER REFERENCES Student (sid), phone TEXT PRIMARY KEY NOT NULL)",
        "CREATE TABLE StudentPhone (sid INTEGER REFERENCES Student (sid), phone TEXT NOT NULL, UNIQUE (sid, phone))",
    ],
    'tx-rollback': [
        "BEGIN;\nUPDATE Takes SET grade = 'A' WHERE sid = 3 AND cid = 'CS201';\nCOMMIT;",
        "BEGIN;\nROLLBACK;",
        "UPDATE Takes SET grade = 'A' WHERE sid = 3 AND cid = 'CS201';\nUPDATE Takes SET grade = NULL WHERE sid = 3 AND cid = 'CS201';",
        "BEGIN;\nUPDATE Takes SET grade = 'A' WHERE sid = 3 AND cid = 'CS201';\nROLLBACK;\n"
        "UPDATE Takes SET grade = 'B' WHERE sid = 3 AND cid = 'CS201';",
        "BEGIN;\nUPDATE Takes SET grade = 'A' WHERE sid = 3 AND cid = 'CS201';\nROLLBACK;\nCOMMIT;",
    ],
    'tx-commit': [
        "UPDATE Account SET balance = balance - 100 WHERE id = 1;\nUPDATE Account SET balance = balance + 100 WHERE id = 3;\nCOMMIT;",
        "BEGIN;\nUPDATE Account SET balance = balance - 100 WHERE id = 1;\nCOMMIT;",
        "BEGIN;\nUPDATE Account SET balance = balance - 100 WHERE id = 1;\n"
        "UPDATE Account SET balance = balance + 100 WHERE id = 3;\nROLLBACK;",
        "BEGIN;\nUPDATE Account SET balance = balance + 100 WHERE id = 3;\n"
        "UPDATE Account SET balance = balance + 100 WHERE id = 1;\nCOMMIT;",
    ],
}


def simulate(steps):
    """Run one schedule with the transactions from schedules.json."""
    data = dict(SCHEDULES['initial'])
    local, reads = {}, {}
    for step in steps:
        transaction, operation, item = step[:2], step[2], step[3]
        if operation == 'r':
            local[(transaction, item)] = data[item]
            reads.setdefault(transaction, {})[item] = data[item]
        else:
            value = local[(transaction, item)]
            local[(transaction, item)] = eval(SCHEDULES['transactions'][transaction][item], {'__builtins__': {}}, {'value': value})
            data[item] = local[(transaction, item)]
    edges = set()
    for index, first in enumerate(steps):
        for second in steps[index + 1:]:
            if first[:2] != second[:2] and first[3] == second[3] and 'w' in (first[2], second[2]):
                edges.add((first[:2], second[:2]))
    return data, sorted(edges), reads


def has_cycle(edges):
    done, stack = set(), set()

    def visit(node):
        if node in stack:
            return True
        if node in done:
            return False
        stack.add(node)
        found = any(visit(b) for a, b in edges if a == node)
        stack.discard(node)
        done.add(node)
        return found
    return any(visit(node) for node in {node for edge in edges for node in edge})


# ---- locks (Exercise 3): events are XA / SA (lock exclusive / shared), UA (unlock), rA, wB.

def compatible(holders, transaction, mode):
    """A request is granted when every other holder has a shared lock; the only holder may upgrade."""
    return all(mode == 'S' and held == 'S' for other, held in holders.items() if other != transaction)


def two_phase(program):
    """True if no lock request follows the first unlock."""
    seen_unlock = False
    for event in program:
        if event[0] == 'U':
            seen_unlock = True
        elif seen_unlock and event[0] in 'SX':
            return False
    return True


def new_lock_state():
    return {'data': dict(SCHEDULES['initial']), 'local': {}, 'holders': {}, 'undo': [], 'order': [], 'pos': {}, 'pending': {}}


def issue(state, transaction, event, log=False):
    """Apply one event of a transaction: X or S (lock), U (unlock), r (read), w (write); event is two characters.

    Returns False when the lock request has to wait. With log=True, the reads and writes are
    recorded in the order they happen, and the stored value before each write, so that a
    victim can be rolled back.
    """
    kind, item = event
    if kind == 'U':
        del state['holders'][item][transaction]
    elif kind in 'SX':
        if not compatible(state['holders'].get(item, {}), transaction, kind):
            return False
        state['holders'].setdefault(item, {})[transaction] = kind
    elif kind == 'r':
        state['local'][(transaction, item)] = state['data'][item]
        if log:
            state['order'].append(transaction + event)
    else:
        if log:
            state['order'].append(transaction + event)
            state['undo'].append((transaction, item, state['data'][item]))
        value = state['local'][(transaction, item)]
        state['data'][item] = state['local'][(transaction, item)] = eval(
            SCHEDULES['transactions'][transaction][item], {'__builtins__': {}}, {'value': value})
    return True


def run_locks(programs, state=None):
    """Each ready transaction issues one event per round; an incompatible request blocks it until it is granted.

    Returns the state, the requests that had to wait, and whether a round passed with no progress (a deadlock).
    """
    if state is None:
        state = new_lock_state()
    for transaction in programs:
        state['pos'].setdefault(transaction, 0)
    waits = []
    while True:
        progress = False
        for transaction, program in programs.items():
            if state['pos'][transaction] == len(program):
                continue
            if transaction in state['pending']:
                if not issue(state, transaction, state['pending'][transaction]):
                    continue
                del state['pending'][transaction]
            else:
                event = program[state['pos'][transaction]]
                if not issue(state, transaction, event, True):
                    state['pending'][transaction] = event
                    waits.append([transaction, event])
                    continue
            state['pos'][transaction] += 1
            progress = True
        if all(state['pos'][t] == len(programs[t]) for t in programs):
            return state, waits, False
        if not progress:
            return state, waits, True


def replay_locks(events):
    """Issue events named T1XA, T2rB, T1UA ... in the given order; return the state, whether every lock request
    was grantable, and the reads and writes in the order they happened."""
    state = new_lock_state()
    for event in events:
        if not issue(state, event[:2], event[2:], True):
            return state, False, state['order']
    return state, True, state['order']


def check_locks(page):
    """Re-derive what Exercise 3 and optional practice 7 state about locks; return the number of failures."""
    locks = SCHEDULES['locks']
    failures = 0

    def report(ok, message):
        print(f"{'PASS' if ok else 'FAIL'} week7 {message}")
        return not ok

    def quoted(plan):
        return page is not None and plan['page'] in page

    cases = locks['compatibility']
    results = [(f"{transaction} lock-{mode}({item})", compatible(cases['held'].get(item, {}), transaction, mode))
               for transaction, mode, item, granted in cases['requests']]
    failures += report(results == [(f"{t} lock-{m}({i})", g) for t, m, i, g in cases['requests']],
                       'lock compatibility: ' + ', '.join(f"{name} {'granted' if got else 'waits'}" for name, got in results))

    plan = locks['s1_two_phase']
    state, waits, deadlock = run_locks(plan['programs'])
    on_page = quoted(plan)
    ok = (all(two_phase(program) for program in plan['programs'].values()) and not deadlock and waits == plan['waits']
          and state['data'] == plan['final'] and state['order'] == plan['order'] and on_page)
    failures += report(ok, f"S1 under two-phase locking: T2 waits at {waits}, then {state['order'][:4]} ... "
                     f"with final A = {state['data']['A']:g}, B = {state['data']['B']:g}" + ('' if on_page else '; page does not quote it'))

    plan = locks['s1_early_release']
    s1 = next(schedule for schedule in SCHEDULES['schedules'] if schedule['id'] == plan['schedule'])
    state, legal, order = replay_locks(plan['events'])
    phases = {transaction: two_phase([event[2:] for event in plan['events'] if event.startswith(transaction)])
              for transaction in sorted({step[:2] for step in s1['steps']})}
    ok = legal and not any(phases.values()) and order == s1['steps'] and state['data'] == s1['final']
    failures += report(ok, f"S1 needs locks requested after unlocks: with the early releases every request is grantable={legal}, "
                     f"two-phase={phases}")

    plan = locks['deadlock']
    state, waits, deadlock = run_locks(plan['programs'])
    victim = plan['victim']
    others = {transaction: program for transaction, program in plan['programs'].items() if transaction != victim}
    # The victim is rolled back and its locks released; the other transaction continues; the victim then starts again.
    for transaction, item, old in reversed(state['undo']):
        if transaction == victim:
            state['data'][item] = old
    for held in state['holders'].values():
        held.pop(victim, None)
    state['pos'][victim] = 0
    state['pending'].pop(victim, None)
    state['local'] = {key: value for key, value in state['local'].items() if key[0] != victim}
    state, _, stuck = run_locks(others, state)
    state, _, stuck_again = run_locks({victim: plan['programs'][victim]}, state)
    on_page = quoted(plan)
    ok = (deadlock and waits == plan['waits'] and not stuck and not stuck_again and state['data'] == plan['final'] and on_page)
    failures += report(ok, f"deadlock between T3 and T4: waiting {waits}, deadlock={deadlock}; after rolling back {victim} "
                     f"and rerunning it, A = {state['data']['A']:g}, B = {state['data']['B']:g}" + ('' if on_page else '; page does not quote it'))

    plan = locks['upgrade_deadlock']
    _, waits, deadlock = run_locks(plan['programs'])
    ok = deadlock and waits == plan['waits']
    failures += report(ok, f"optional upgrade deadlock: two-phase with shared locks first, waiting {waits}, deadlock={deadlock}")
    return failures

def main():
    failures = 0
    tables = database().execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").fetchall()
    expected_tables = [('Account',), ('Course',), ('Instructor',), ('Student',), ('Takes',)]
    failures += tables != expected_tables
    print(f"{'PASS' if tables == expected_tables else 'FAIL'} week7 seed builds exactly the five practice tables")

    page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else None
    for schedule in SCHEDULES['schedules']:
        final, edges, _ = simulate(schedule['steps'])
        ok = (final == schedule['final'] and [list(edge) for edge in edges] == schedule['edges']
              and has_cycle(edges) == schedule['cycle'])
        on_page = page is not None and schedule['page'] in page
        ok = ok and on_page
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} week7 schedule {schedule['label']}: A = {final['A']:g}, B = {final['B']:g}, "
              f"edges {edges}, cycle {has_cycle(edges)}"
              + ('' if on_page else '; page not built' if page is None else f"; page does not quote {schedule['page']!r}"))
    dirty = SCHEDULES['dirty_read']
    _, _, reads = simulate(dirty['steps'])
    on_page = page is not None and dirty['page'] in page
    ok = reads.get('T3') == dirty['reads']['T3'] and on_page
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'} week7 dirty-read schedule: T3 reads {reads.get('T3')}"
          + ('' if on_page else '; page not built' if page is None else f"; page does not quote {dirty['page']!r}"))

    # Claims the page makes without a check cell.
    db = database()
    db.execute("CREATE TABLE Advisor (sid INTEGER REFERENCES Student (sid), iid INTEGER REFERENCES Instructor (iid))")
    db.execute("INSERT INTO Advisor (sid, iid) VALUES (1, 1)")
    db.execute("INSERT INTO Advisor (sid, iid) VALUES (1, 2)")
    accepted = db.execute('SELECT * FROM Advisor').fetchall()
    failures += accepted != [(1, 1), (1, 2)]
    print(f"{'PASS' if accepted == [(1, 1), (1, 2)] else 'FAIL'} week7 exit check: an Advisor table without a key accepts two advisors for Ana")
    db = database()
    db.execute("CREATE TABLE Advisor (sid INTEGER REFERENCES Student (sid), iid INTEGER PRIMARY KEY REFERENCES Instructor (iid))")
    outcomes = []
    for row in [(1, 1), (2, 1), (1, 2)]:
        try:
            db.execute('INSERT INTO Advisor (sid, iid) VALUES (?, ?)', row)
            outcomes.append('accepted')
        except sqlite3.IntegrityError as error:
            outcomes.append(f'rejected ({error})')
    expected = ['accepted', 'rejected (UNIQUE constraint failed: Advisor.iid)', 'accepted']
    failures += outcomes != expected
    print(f"{'PASS' if outcomes == expected else 'FAIL'} week7 written answer: PRIMARY KEY (iid) rejects an instructor's second student and accepts a second advisor")

    prereq = (SOL / 'optional/prereq.solution.sql').read_text(encoding='utf-8')
    db = database()
    db.executescript(prereq)
    outcomes = []
    for row in [('CS201', 'CS101'), ('CS201', 'MA101'), ('CS201', 'CS101'), ('XX', 'CS101'), ('CS101', 'CS101')]:
        try:
            db.execute('INSERT INTO Prereq (course_id, prereq_id) VALUES (?, ?)', row)
            outcomes.append('accepted')
        except sqlite3.IntegrityError as error:
            outcomes.append(str(error))
    expected = ['accepted', 'accepted', 'UNIQUE constraint failed: Prereq.course_id, Prereq.prereq_id',
                'FOREIGN KEY constraint failed', 'CHECK constraint failed: course_id <> prereq_id']
    failures += outcomes != expected
    print(f"{'PASS' if outcomes == expected else 'FAIL'} week7 optional prereq reference: outcomes {outcomes}")
    db = database()
    db.executescript(re.sub(r',\s*CHECK \([^)]*\)', '', prereq))
    db.execute("INSERT INTO Prereq (course_id, prereq_id) VALUES ('CS101', 'CS101')")
    accepted = db.execute("SELECT * FROM Prereq WHERE course_id = prereq_id").fetchall()
    failures += accepted != [('CS101', 'CS101')]
    print(f"{'PASS' if accepted == [('CS101', 'CS101')] else 'FAIL'} week7 optional prereq without the CHECK accepts a course as its own prerequisite")

    failures += check_locks(page)

    for task, wrong in MUTANTS.items():
        for sql in wrong:
            reason = judge(task, sql)
            failures += reason is None
            print(f"{'PASS' if reason else 'FAIL'} week7 {task} rejects a wrong answer" + (f' ({reason})' if reason else ''))
    tasks = sorted(path.name.removesuffix('.solution.sql') for path in SOL.glob('*.solution.sql'))
    if sorted(CONTRACT) != tasks or sorted(p.name.removesuffix('.stub.sql') for p in SOL.glob('*.stub.sql')) != tasks:
        print('FAIL contract, solution, and stub task lists differ')
        return 1
    for task in tasks:
        for kind in ('solution', 'stub'):
            reason = judge(task, (SOL / f'{task}.{kind}.sql').read_text(encoding='utf-8'))
            ok = (reason is None) == (kind == 'solution')
            failures += not ok
            print(f"{'PASS' if ok else 'FAIL'} week7 {task} {kind}"
                  + (' passes' if kind == 'solution' else f' fails as expected ({reason})') if ok
                  else f"FAIL week7 {task} {kind}: {reason or 'starter passed its own check'}")
    print(f'SQLite {sqlite3.sqlite_version}')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
