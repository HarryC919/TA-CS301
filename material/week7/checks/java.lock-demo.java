// Exercise 2, part 3: two connections to one small database file.
// Predict (a), (b), and (c) in the Markdown cell above before running this.
// Running the cell again builds a new temporary database, so it always starts the same way.
org.sqlite.SQLiteConfig config = new org.sqlite.SQLiteConfig();
config.setBusyTimeout(1000);
Path folder = Files.createTempDirectory("cs301-lock");
String url = "jdbc:sqlite:" + folder.resolve("bank.db");
Connection t1 = config.createConnection(url);
Connection t2 = config.createConnection(url);
try {
    Db.runScript(t1, Db.ACCOUNT_SEED);
    Db.execute(t1, "BEGIN IMMEDIATE");
    Db.execute(t1, "UPDATE Account SET balance = balance - 100 WHERE id = 1");
    System.out.println("T1 has begun and subtracted 100 from account 1, without committing.");
    System.out.println("(a) T2 reads account 1: " + Db.one(t2, "SELECT balance FROM Account WHERE id = 1"));
    System.out.println("T1 itself reads account 1: " + Db.one(t1, "SELECT balance FROM Account WHERE id = 1"));
    long start = System.currentTimeMillis();
    try {
        Db.execute(t2, "BEGIN IMMEDIATE");
        System.out.println("(b) T2 got the lock (unexpected)");
    } catch (SQLException error) {
        System.out.println("(b) T2: BEGIN IMMEDIATE failed after " + (System.currentTimeMillis() - start) + " ms: " + error.getMessage());
    }
    Db.execute(t1, "COMMIT");
    System.out.println("T1: COMMIT");
    System.out.println("(c) T2 reads account 1: " + Db.one(t2, "SELECT balance FROM Account WHERE id = 1"));
    Db.execute(t2, "BEGIN IMMEDIATE");
    System.out.println("T2: BEGIN IMMEDIATE succeeds now.");
    Db.execute(t2, "ROLLBACK");
} finally {
    t2.close();
    t1.close();
    Db.deleteFolder(folder);
    System.out.println("Temporary database deleted: " + !Files.exists(folder));
}
