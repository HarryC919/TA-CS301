// Setup: run this cell after the %maven cell (and again after restarting the kernel).
// Every check, and every run of the scratch cell, starts from a fresh in-memory copy
// of the practice database, so nothing you run can damage later exercises.
import java.sql.*;
import java.nio.file.*;
import java.util.*;

class Db {
    static final String SEED = """
{{SEED}}""";

    // The two two-connection cells (Exercise 2, part 3; Exercise 3, part 6) build this
    // one-table database in a temporary file.
    static final String ACCOUNT_SEED = """
{{ACCOUNT}}""";

    /** What checkDdl expects: the table, its key columns, and the insertions to try. */
    static class DdlSpec {
        final String table, ok;
        final String[] columns, primaryKey;
        final Object[][] trials;   // {row, rejected by (null: must be accepted), printed}

        DdlSpec(String table, String[] columns, String[] primaryKey, String ok, Object[][] trials) {
            this.table = table;
            this.columns = columns;
            this.primaryKey = primaryKey;
            this.ok = ok;
            this.trials = trials;
        }
    }

    /** What checkTransaction expects: the watched table just before the COMMIT or ROLLBACK, and after it. */
    static class TxSpec {
        final String table, ok;
        final String[] columns, requires, atEnd, after;

        TxSpec(String table, String[] columns, String[] requires, String ok, String[] atEnd, String[] after) {
            this.table = table;
            this.columns = columns;
            this.requires = requires;
            this.ok = ok;
            this.atEnd = atEnd;
            this.after = after;
        }
    }

    static final DdlSpec ADVISOR = {{ADVISOR}};

    static final DdlSpec PHONE = {{PHONE}};

    static final TxSpec TX_ROLLBACK = {{TX_ROLLBACK}};

    static final TxSpec TX_COMMIT = {{TX_COMMIT}};

    /** A new in-memory practice database with foreign keys enforced. */
    static Connection fresh() throws SQLException {
        Connection db = DriverManager.getConnection("jdbc:sqlite::memory:");
        try (Statement st = db.createStatement()) {
            st.execute("PRAGMA foreign_keys = ON");
        }
        runScript(db, SEED);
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

    static void runScript(Connection db, String sql) throws SQLException {
        try (Statement st = db.createStatement()) {
            for (String statement : statements(sql)) st.execute(statement);
        }
    }

    /** The statement without comments, in upper case. */
    static String code(String statement) {
        return String.join(" ", statement.replaceAll("--[^\\n]*", " ").trim().toUpperCase().split("\\s+"));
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

    /** Every row of `rows`, each one as a single "value | value" string. */
    static List<String> joinedRows(List<List<String>> rows) {
        List<String> result = new ArrayList<>();
        for (List<String> row : rows) result.add(joined(row));
        return result;
    }

    /** The rows of `table`, ordered by its columns; every value as text. */
    static List<List<String>> rows(Connection db, String table, String... columns) throws SQLException {
        String list = String.join(", ", columns);
        List<List<String>> result = new ArrayList<>();
        try (Statement st = db.createStatement();
             ResultSet rs = st.executeQuery("SELECT " + list + " FROM " + table + " ORDER BY " + list)) {
            while (rs.next()) {
                List<String> row = new ArrayList<>();
                for (int i = 1; i <= columns.length; i++) row.add(text(rs.getObject(i)));
                result.add(row);
            }
        }
        return result;
    }

    /** Execute one statement and print its rows if it is a query. */
    static void step(Connection db, String sql) throws SQLException {
        try (Statement st = db.createStatement()) {
            boolean hasResult = st.execute(sql);
            if (!hasResult) return;
            List<String> columns = new ArrayList<>();
            List<List<String>> printed = new ArrayList<>();
            try (ResultSet rs = st.getResultSet()) {
                ResultSetMetaData meta = rs.getMetaData();
                for (int i = 1; i <= meta.getColumnCount(); i++) columns.add(meta.getColumnLabel(i));
                while (rs.next()) {
                    List<String> row = new ArrayList<>();
                    for (int i = 1; i <= columns.size(); i++) row.add(text(rs.getObject(i)));
                    printed.add(row);
                }
            }
            printTable(columns, printed);
        }
    }

    /** Run the statements of a script, in order, on a fresh database. */
    static void run(String script) {
        try (Connection db = fresh()) {
            try {
                for (String statement : statements(script)) step(db, statement);
            } catch (SQLException error) {
                System.out.println("SQLite rejected a statement: " + error.getMessage());
            }
        } catch (SQLException error) {
            throw new AssertionError(error.getMessage());
        }
    }

    static String shown(Object[] row) {
        List<String> cells = new ArrayList<>();
        for (Object value : row) cells.add(text(value));
        return "(" + String.join(", ", cells) + ")";
    }

    /** Run your CREATE TABLE on a fresh database, check the key, then try some insertions. */
    static void checkDdl(String ddl, DdlSpec spec) {
        try (Connection db = fresh()) {
            try {
                runScript(db, ddl);
            } catch (SQLException error) {
                throw new AssertionError("SQLite rejected your CREATE TABLE: " + error.getMessage());
            }
            boolean exists = false;
            List<String> key = new ArrayList<>();
            try (Statement st = db.createStatement(); ResultSet rs = st.executeQuery("PRAGMA table_info(" + spec.table + ")")) {
                TreeMap<Integer, String> keyColumns = new TreeMap<>();
                while (rs.next()) {
                    exists = true;
                    if (rs.getInt("pk") > 0) keyColumns.put(rs.getInt("pk"), rs.getString("name"));
                }
                key.addAll(keyColumns.values());
            }
            if (!exists) throw new AssertionError("Not yet: there is no table named " + spec.table + ". Write its CREATE TABLE.");
            if (!key.equals(Arrays.asList(spec.primaryKey)))
                throw new AssertionError("Not yet: the primary key of " + spec.table + " should be "
                        + Arrays.asList(spec.primaryKey) + ", found " + key + ".");
            String marks = String.join(", ", Collections.nCopies(spec.columns.length, "?"));
            for (Object[] trial : spec.trials) {
                Object[] row = (Object[]) trial[0];
                String rejectedBy = (String) trial[1];
                String outcome = null;
                try (PreparedStatement insert = db.prepareStatement("INSERT INTO " + spec.table + " ("
                        + String.join(", ", spec.columns) + ") VALUES (" + marks + ")")) {
                    for (int i = 0; i < row.length; i++) insert.setObject(i + 1, row[i]);
                    insert.executeUpdate();
                } catch (SQLException error) {
                    outcome = error.getMessage();
                }
                if ((Boolean) trial[2])
                    System.out.println("INSERT " + shown(row) + ": " + (outcome == null ? "accepted" : "rejected (" + outcome + ")"));
                if (rejectedBy == null && outcome != null)
                    throw new AssertionError("Not yet: " + shown(row) + " should be accepted.");
                if (rejectedBy != null && (outcome == null || !outcome.toUpperCase().contains(rejectedBy)))
                    throw new AssertionError("Not yet: " + shown(row) + " should be rejected by a " + rejectedBy + " constraint.");
            }
        } catch (SQLException error) {
            throw new AssertionError("SQLite error: " + error.getMessage());
        }
        System.out.println(spec.ok);
    }

    static class TxResult {
        final List<String> atEnd, after;

        TxResult(List<String> atEnd, List<String> after) {
            this.atEnd = atEnd;
            this.after = after;
        }
    }

    /** Run one transaction script on a fresh database and return the watched table before and after the end. */
    static TxResult runTransaction(String script, String table, String... columns) {
        try (Connection db = fresh()) {
            try {
                List<String> steps = statements(script);
                if (steps.isEmpty()) throw new AssertionError("Not yet: no statements. Write your transaction inside the string.");
                List<String> kinds = new ArrayList<>();
                for (String statement : steps) kinds.add(code(statement).split(" ")[0]);
                if (!kinds.get(0).equals("BEGIN"))
                    throw new AssertionError("Not yet: a transaction script must start with BEGIN.");
                int end = -1;
                for (int i = 1; i < kinds.size(); i++) {
                    String kind = kinds.get(i);
                    if (kind.equals("COMMIT") || kind.equals("ROLLBACK")) {
                        if (end != -1) throw new AssertionError("Not yet: a transaction script needs exactly one COMMIT or ROLLBACK.");
                        end = i;
                    } else if (kind.equals("BEGIN") || kind.equals("END")) {
                        throw new AssertionError("Not yet: one BEGIN per transaction script.");
                    } else if (end != -1 && !kind.equals("SELECT")) {
                        throw new AssertionError("Not yet: after the COMMIT or ROLLBACK, only SELECT statements are allowed.");
                    }
                }
                if (end == -1) throw new AssertionError("Not yet: a transaction script needs exactly one COMMIT or ROLLBACK.");
                for (int i = 0; i < end; i++) step(db, steps.get(i));
                List<String> atEnd = joinedRows(rows(db, table, columns));
                step(db, steps.get(end));
                for (int i = end + 1; i < steps.size(); i++) step(db, steps.get(i));
                return new TxResult(atEnd, joinedRows(rows(db, table, columns)));
            } catch (SQLException error) {
                throw new AssertionError("SQLite rejected a statement: " + error.getMessage());
            }
        } catch (SQLException error) {
            throw new AssertionError(error.getMessage());
        }
    }

    static void checkTransaction(String script, TxSpec spec) {
        String code = String.join(" ", statements(script).stream().map(Db::code).toList());
        for (String word : spec.requires)
            if (!code.contains(word)) throw new AssertionError("Not yet: this task asks you to use " + word + ".");
        TxResult result = runTransaction(script, spec.table, spec.columns);
        if (!result.atEnd.equals(Arrays.asList(spec.atEnd)))
            throw new AssertionError("Not yet: just before the COMMIT or ROLLBACK, " + spec.table
                    + " should be\n  " + Arrays.asList(spec.atEnd) + "\nbut was\n  " + result.atEnd);
        if (!result.after.equals(Arrays.asList(spec.after)))
            throw new AssertionError("Not yet: after the transaction, " + spec.table
                    + " should be\n  " + Arrays.asList(spec.after) + "\nbut was\n  " + result.after);
        System.out.println(spec.ok);
    }

    static void execute(Connection db, String sql) throws SQLException {
        try (Statement st = db.createStatement()) {
            st.execute(sql);
        }
    }

    /** The first column of the first row. */
    static String one(Connection db, String sql) throws SQLException {
        try (Statement st = db.createStatement(); ResultSet rs = st.executeQuery(sql)) {
            return rs.next() ? rs.getString(1) : "none";
        }
    }

    /** Delete the temporary database folder (the database, its journal, and the folder). */
    static void deleteFolder(Path folder) throws Exception {
        try (java.util.stream.Stream<Path> files = Files.walk(folder)) {
            for (Path file : files.sorted(java.util.Comparator.reverseOrder()).toList()) Files.delete(file);
        }
    }
}

System.out.println("Practice database ready: Student (6 rows), Course (5 rows), Takes (10 rows), "
        + "Instructor (4 rows), Account (3 rows).");
