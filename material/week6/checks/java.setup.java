// Setup: run this cell after the %maven cell (and again after restarting the kernel).
// Every show(...) and check(...) builds a fresh in-memory copy of the practice
// database, so nothing you run can damage the data used by later exercises.
// The seed below includes the CREATE TABLE for Takes: try Exercise 2 before reading it.
import java.sql.*;
import java.util.*;

class Db {
    static final String SEED_BASE = """
{{SEED_BASE}}""";

    static final String SEED_TAKES_SCHEMA = """
{{SEED_TAKES_SCHEMA}}""";

    static final String SEED_TAKES_DATA = """
{{SEED_TAKES_DATA}}""";

    // Exercise 2 check data: the expected key and the insertions to try (row, rejected by, printed).
    static final String[] TAKES_PRIMARY_KEY = {{TAKES_PRIMARY_KEY}};
    static final Object[][] TAKES_TRIALS = {{TAKES_TRIALS}};

    /** A new in-memory practice database with foreign keys enforced. */
    static Connection fresh(boolean withTakes) throws SQLException {
        Connection db = DriverManager.getConnection("jdbc:sqlite::memory:");
        try (Statement st = db.createStatement()) {
            st.execute("PRAGMA foreign_keys = ON");
        }
        runScript(db, SEED_BASE);
        if (withTakes) runScript(db, SEED_TAKES_SCHEMA + SEED_TAKES_DATA);
        return db;
    }

    /** Split a script into statements, skipping comments and semicolons inside strings. */
    static List<String> statements(String sql) {
        List<String> result = new ArrayList<>();
        StringBuilder current = new StringBuilder();
        int i = 0;
        while (i < sql.length()) {
            char c = sql.charAt(i);
            if (c == '-' && sql.startsWith("--", i)) {            // comment to end of line
                while (i < sql.length() && sql.charAt(i) != '\n') i++;
            } else if (c == '/' && sql.startsWith("/*", i)) {     // block comment
                int end = sql.indexOf("*/", i + 2);
                i = end < 0 ? sql.length() : end + 2;
            } else if (c == '\'') {                               // string literal; '' is a quote
                int j = i + 1;
                while (j < sql.length() && !(sql.charAt(j) == '\'' && !sql.startsWith("''", j))) {
                    j += sql.startsWith("''", j) ? 2 : 1;
                }
                current.append(sql, i, Math.min(j + 1, sql.length()));
                i = j + 1;
            } else if (c == ';') {
                if (!current.toString().isBlank()) result.add(current.toString().trim());
                current.setLength(0);
                i++;
            } else {
                current.append(c);
                i++;
            }
        }
        if (!current.toString().isBlank()) result.add(current.toString().trim());
        return result;
    }

    static int runScript(Connection db, String sql) throws SQLException {
        int changed = 0;
        try (Statement st = db.createStatement()) {
            for (String s : statements(sql)) {
                if (!st.execute(s)) changed += Math.max(0, st.getUpdateCount());
            }
        }
        return changed;
    }

    static String text(Object value) {
        return value == null ? "NULL" : value.toString();
    }

    static void printTable(List<String> columns, List<List<String>> rows) {
        int[] widths = new int[columns.size()];
        for (int i = 0; i < widths.length; i++) {
            widths[i] = columns.get(i).length();
            for (List<String> row : rows) widths[i] = Math.max(widths[i], row.get(i).length());
        }
        StringBuilder rule = new StringBuilder();
        for (int i = 0; i < widths.length; i++) rule.append(i == 0 ? "" : "-+-").append("-".repeat(widths[i]));
        System.out.println(line(columns, widths));
        System.out.println(rule);
        for (List<String> row : rows) System.out.println(line(row, widths));
        System.out.println("(" + rows.size() + " row" + (rows.size() == 1 ? "" : "s") + ")");
    }

    static String line(List<String> values, int[] widths) {
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < values.size(); i++) {
            if (i > 0) out.append(" | ");
            out.append(values.get(i)).append(" ".repeat(widths[i] - values.get(i).length()));
        }
        return out.toString().stripTrailing();
    }

    static String joined(List<String> row) {
        return String.join(" | ", row);
    }

    /** Run exactly one SELECT on a fresh database: the column names, then the rows. */
    static List<List<String>> runQuery(String sql, List<String> columns) {
        List<String> parts = statements(sql);
        if (parts.isEmpty())
            throw new AssertionError("No result table: write one SELECT statement (the starter contains only comments).");
        if (parts.size() > 1)
            throw new AssertionError("Write exactly one statement; found " + parts.size() + ".");
        try (Connection db = fresh(true); Statement st = db.createStatement()) {
            if (!st.execute(parts.get(0)))
                throw new AssertionError("No result table: write one SELECT statement.");
            List<List<String>> rows = new ArrayList<>();
            try (ResultSet rs = st.getResultSet()) {
                ResultSetMetaData meta = rs.getMetaData();
                for (int i = 1; i <= meta.getColumnCount(); i++) columns.add(meta.getColumnLabel(i));
                while (rs.next()) {
                    List<String> row = new ArrayList<>();
                    for (int i = 1; i <= meta.getColumnCount(); i++) row.add(text(rs.getObject(i)));
                    rows.add(row);
                }
            }
            return rows;
        } catch (SQLException error) {
            throw new AssertionError("SQLite rejected the query: " + error.getMessage());
        }
    }

    /** Run one SELECT statement on a fresh database and print its result. */
    static void show(String sql) {
        List<String> columns = new ArrayList<>();
        try {
            printTable(columns, runQuery(sql, columns));
        } catch (AssertionError problem) {
            System.out.println(problem.getMessage());
        }
    }

    /** Compare a query's rows ("value | value") with the expected rows. */
    static void check(String sql, boolean ordered, String[] requires, String... expected) {
        List<String> columns = new ArrayList<>();
        List<List<String>> rows = runQuery(sql, columns);
        printTable(columns, rows);
        String code = String.join(" ", sql.replaceAll("--[^\\n]*", " ").toUpperCase().trim().split("\\s+"));
        for (String word : requires)
            if (!code.contains(word)) throw new AssertionError("Not yet: this task asks you to use " + word + ".");
        List<String> actual = new ArrayList<>();
        for (List<String> row : rows) actual.add(joined(row));
        List<String> want = Arrays.asList(expected);
        List<String> sortedActual = new ArrayList<>(actual), sortedWant = new ArrayList<>(want);
        Collections.sort(sortedActual);
        Collections.sort(sortedWant);
        if (!sortedActual.equals(sortedWant))
            throw new AssertionError("Not yet: expected these rows" + (ordered ? " in this order" : " (any order, duplicates count)") + ":\n  " + want);
        if (ordered && !actual.equals(want))
            throw new AssertionError("The rows are right, but the order is not: check ORDER BY.");
        System.out.println("OK: matches the expected rows.");
    }

    /** Build Student and Course, run your CREATE TABLE, then try some insertions. */
    static void checkTakesDdl(String ddl) {
        checkTakesDdl(ddl, TAKES_PRIMARY_KEY, TAKES_TRIALS);
    }

    static void checkTakesDdl(String ddl, String[] primaryKey, Object[][] trials) {
        try (Connection db = fresh(false)) {
            try {
                runScript(db, ddl);
            } catch (SQLException error) {
                throw new AssertionError("SQLite rejected your CREATE TABLE: " + error.getMessage());
            }
            try {
                runScript(db, SEED_TAKES_DATA);
            } catch (SQLException error) {
                throw new AssertionError("The ten sample enrollments (one has a NULL grade) must all be accepted, but SQLite said: " + error.getMessage());
            }
            TreeMap<Integer, String> keyColumns = new TreeMap<>();
            try (Statement st = db.createStatement(); ResultSet rs = st.executeQuery("PRAGMA table_info(Takes)")) {
                while (rs.next()) if (rs.getInt("pk") > 0) keyColumns.put(rs.getInt("pk"), rs.getString("name"));
            }
            List<String> key = new ArrayList<>(keyColumns.values());
            if (!key.equals(Arrays.asList(primaryKey)))
                throw new AssertionError("Not yet: the primary key should be " + Arrays.asList(primaryKey) + ", found " + key + ".");
            for (Object[] trial : trials) {
                Object[] row = (Object[]) trial[0];
                String rejectedBy = (String) trial[1];
                String outcome = null;
                try (PreparedStatement insert = db.prepareStatement("INSERT INTO Takes (sid, cid, grade) VALUES (?, ?, ?)")) {
                    for (int i = 0; i < 3; i++) insert.setObject(i + 1, row[i]);
                    insert.executeUpdate();
                } catch (SQLException error) {
                    outcome = error.getMessage();
                }
                String shownRow = "(" + text(row[0]) + ", " + text(row[1]) + ", " + text(row[2]) + ")";
                if ((Boolean) trial[2])
                    System.out.println("INSERT " + shownRow + ": " + (outcome == null ? "accepted" : "rejected (" + outcome + ")"));
                if (rejectedBy == null && outcome != null)
                    throw new AssertionError("Not yet: " + shownRow + " should be accepted.");
                if (rejectedBy != null && (outcome == null || !outcome.toUpperCase().contains(rejectedBy)))
                    throw new AssertionError("Not yet: " + shownRow + " should be rejected by a " + rejectedBy + " constraint.");
            }
        } catch (SQLException error) {
            throw new AssertionError("SQLite error: " + error.getMessage());
        }
        System.out.println("OK: keys and constraints behave as required.");
    }

    /** Run your UPDATE/DELETE statements, then compare the whole Takes table. */
    static void checkTakesDml(String sql, int changes, String... expectedTakes) {
        int changed;
        List<String> actual = new ArrayList<>();
        try (Connection db = fresh(true)) {
            try {
                changed = runScript(db, sql);
            } catch (SQLException error) {
                throw new AssertionError("SQLite rejected a statement: " + error.getMessage());
            }
            List<List<String>> rows = new ArrayList<>();
            try (Statement st = db.createStatement();
                 ResultSet rs = st.executeQuery("SELECT sid, cid, grade FROM Takes ORDER BY sid, cid")) {
                while (rs.next()) rows.add(List.of(text(rs.getObject(1)), text(rs.getObject(2)), text(rs.getObject(3))));
            }
            printTable(List.of("sid", "cid", "grade"), rows);
            for (List<String> row : rows) actual.add(joined(row));
        } catch (SQLException error) {
            throw new AssertionError("SQLite error: " + error.getMessage());
        }
        if (changed != changes)
            throw new AssertionError("Not yet: your statements changed " + changed + " row(s); exactly " + changes + " should change. Check each WHERE clause.");
        if (!actual.equals(Arrays.asList(expectedTakes)))
            throw new AssertionError("Not yet: Takes does not have the expected rows.");
        System.out.println("OK: Takes has exactly the expected rows.");
    }
}

System.out.println("Practice database helpers ready: Db.show(sql) and the check cells below.");
