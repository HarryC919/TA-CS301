# Exercise 2, part 3: two connections to one small database file.
# Predict (a), (b), and (c) in the Markdown cell above before running this.
# Running the cell again builds a new temporary database, so it always starts the same way.
import os
import shutil
import sqlite3
import tempfile
import time

folder = tempfile.mkdtemp(prefix="cs301-lock-")
path = os.path.join(folder, "bank.db")
seed = sqlite3.connect(path, isolation_level=None)
seed.executescript(ACCOUNT_SEED)
seed.close()
t1 = sqlite3.connect(path, isolation_level=None, timeout=1)
t2 = sqlite3.connect(path, isolation_level=None, timeout=1)
try:
    t1.execute("BEGIN IMMEDIATE")
    t1.execute("UPDATE Account SET balance = balance - 100 WHERE id = 1")
    print("T1 has begun and subtracted 100 from account 1, without committing.")
    print("(a) T2 reads account 1:", t2.execute("SELECT balance FROM Account WHERE id = 1").fetchone()[0])
    print("T1 itself reads account 1:", t1.execute("SELECT balance FROM Account WHERE id = 1").fetchone()[0])
    start = time.time()
    try:
        t2.execute("BEGIN IMMEDIATE")
        print("(b) T2 got the lock (unexpected)")
    except sqlite3.OperationalError as error:
        print(f"(b) T2: BEGIN IMMEDIATE failed after {time.time() - start:.1f} s: {error}")
    t1.execute("COMMIT")
    print("T1: COMMIT")
    print("(c) T2 reads account 1:", t2.execute("SELECT balance FROM Account WHERE id = 1").fetchone()[0])
    t2.execute("BEGIN IMMEDIATE")
    print("T2: BEGIN IMMEDIATE succeeds now.")
    t2.execute("ROLLBACK")
finally:
    t2.close()
    t1.close()
    shutil.rmtree(folder, ignore_errors=True)
    print("Temporary database deleted:", not os.path.exists(folder))
