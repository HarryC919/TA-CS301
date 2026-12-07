-- Exercise 1, part 4. A student may have several phone numbers.
-- This table runs, but the check rejects one insertion that should be accepted.
CREATE TABLE StudentPhone (
    sid INTEGER PRIMARY KEY REFERENCES Student (sid),
    phone TEXT NOT NULL
);
