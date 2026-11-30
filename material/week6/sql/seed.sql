-- Recitation 6 practice database (SQLite). Canonical source for the page, the
-- notebooks, and tools/verify_week6.sh. The bracketed marker lines split the file
-- so Exercise 2 can rebuild the database without the Takes table.

-- [base]
CREATE TABLE Student (
    sid   INTEGER PRIMARY KEY,
    sname TEXT NOT NULL,
    major TEXT
);

CREATE TABLE Course (
    cid     TEXT PRIMARY KEY,
    title   TEXT NOT NULL,
    dept    TEXT NOT NULL,
    credits INTEGER NOT NULL CHECK (credits > 0)
);

INSERT INTO Student (sid, sname, major) VALUES
    (1, 'Ana',  'CS'),
    (2, 'Ben',  'Math'),
    (3, 'Chen', 'CS'),
    (4, 'Dana', 'Physics'),
    (5, 'Eli',  'Math'),
    (6, 'Fay',  NULL);

INSERT INTO Course (cid, title, dept, credits) VALUES
    ('CS101', 'Intro to Programming', 'CS',   4),
    ('CS201', 'Data Structures',      'CS',   4),
    ('MA101', 'Calculus',             'MATH', 4),
    ('MA201', 'Linear Algebra',       'MATH', 3),
    ('PH101', 'Mechanics',            'PHYS', 3);

-- [takes-schema]
CREATE TABLE Takes (
    sid   INTEGER REFERENCES Student (sid),
    cid   TEXT    REFERENCES Course (cid),
    grade TEXT    CHECK (grade IN ('A', 'B', 'C', 'D', 'F')),
    PRIMARY KEY (sid, cid)
);

-- [takes-data]
INSERT INTO Takes (sid, cid, grade) VALUES
    (1, 'CS101', 'A'),
    (1, 'CS201', 'B'),
    (1, 'MA101', 'A'),
    (2, 'MA101', 'B'),
    (2, 'MA201', 'A'),
    (3, 'CS101', 'B'),
    (3, 'CS201', NULL),
    (4, 'CS101', 'C'),
    (4, 'MA101', 'C'),
    (5, 'MA201', 'B');
