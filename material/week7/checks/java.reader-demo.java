// Exercise 3, part 6: a reader and a writer on one small database file.
// Predict (a), (b), and (c) in the Markdown cell above before running this.
// Running the cell again builds a new temporary database, so it always starts the same way.
org.sqlite.SQLiteConfig config = new org.sqlite.SQLiteConfig();
config.setBusyTimeout(1000);
Path folder = Files.createTempDirectory("cs301-lock");
String url = "jdbc:sqlite:" + folder.resolve("bank.db");
Connection t1 = config.createConnection(url);   // T1 writes account 1
Connection t2 = config.createConnection(url);   // T2 only reads account 2
try {
    Db.runScript(t1, Db.ACCOUNT_SEED);
    Db.execute(t2, "BEGIN");
    System.out.println("T2 reads account 2 inside its read transaction: " + Db.one(t2, "SELECT balance FROM Account WHERE id = 2"));
    Db.execute(t1, "BEGIN IMMEDIATE");
    Db.execute(t1, "UPDATE Account SET balance = balance - 100 WHERE id = 1");
    System.out.println("(a) T1: BEGIN IMMEDIATE and its UPDATE on account 1 succeeded.");
    long start = System.currentTimeMillis();
    try {
        Db.execute(t1, "COMMIT");
        System.out.println("(b) T1: COMMIT succeeded (unexpected)");
    } catch (SQLException error) {
        System.out.println("(b) T1: COMMIT failed after " + (System.currentTimeMillis() - start) + " ms: " + error.getMessage());
    }
    Db.execute(t2, "COMMIT");
    System.out.println("T2: COMMIT (its read transaction ends)");
    Db.execute(t1, "COMMIT");
    System.out.println("(c) T1: COMMIT again succeeds; account 1 holds " + Db.one(t2, "SELECT balance FROM Account WHERE id = 1"));
} finally {
    t2.close();
    t1.close();
    Db.deleteFolder(folder);
    System.out.println("Temporary database deleted: " + !Files.exists(folder));
}
