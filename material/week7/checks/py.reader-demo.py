# Exercise 3, part 6: a reader and a writer on one small database file.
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
t1 = sqlite3.connect(path, isolation_level=None, timeout=1)   # T1 writes account 1
t2 = sqlite3.connect(path, isolation_level=None, timeout=1)   # T2 only reads account 2
try:
    t2.execute("BEGIN")
    print("T2 reads account 2 inside its read transaction:", t2.execute("SELECT balance FROM Account WHERE id = 2").fetchone()[0])
    t1.execute("BEGIN IMMEDIATE")
    t1.execute("UPDATE Account SET balance = balance - 100 WHERE id = 1")
    print("(a) T1: BEGIN IMMEDIATE and its UPDATE on account 1 succeeded.")
    start = time.time()
    try:
        t1.execute("COMMIT")
        print("(b) T1: COMMIT succeeded (unexpected)")
    except sqlite3.OperationalError as error:
        print(f"(b) T1: COMMIT failed after {time.time() - start:.1f} s: {error}")
    t2.execute("COMMIT")
    print("T2: COMMIT (its read transaction ends)")
    t1.execute("COMMIT")
    print("(c) T1: COMMIT again succeeds; account 1 holds", t2.execute("SELECT balance FROM Account WHERE id = 1").fetchone()[0])
finally:
    t2.close()
    t1.close()
    shutil.rmtree(folder, ignore_errors=True)
    print("Temporary database deleted:", not os.path.exists(folder))
