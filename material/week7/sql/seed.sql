-- Recitation 7 practice database: the tables the practice E-R diagram becomes.
-- Student, Course, and Takes come from Recitation 6; Student's address is the
-- composite attribute flattened into three columns, and major is the stud_dept
-- relationship combined into Student (NULL for an undeclared student).
-- Instructor belongs to the diagram; Account is used only by the transaction and lock exercises.
CREATE TABLE Student (
    sid INTEGER PRIMARY KEY,
    sname TEXT NOT NULL,
    major TEXT,
    street TEXT NOT NULL,
    city TEXT NOT NULL,
    postal_code TEXT NOT NULL,
    birth_date TEXT NOT NULL
);
INSERT INTO Student (sid, sname, major, street, city, postal_code, birth_date) VALUES
    (1, 'Ana', 'CS', '8 Duke Avenue', 'Kunshan', '215316', '2005-04-12'),
    (2, 'Ben', 'Math', '15 Wusong Road', 'Shanghai', '200240', '2004-09-30'),
    (3, 'Chen', 'CS', '8 Duke Avenue', 'Kunshan', '215316', '2005-01-17'),
    (4, 'Dana', 'Physics', '199 Renmin Road', 'Suzhou', '215021', '2005-07-03'),
    (5, 'Eli', 'Math', '387 Zhangjiang Road', 'Shanghai', '201203', '2004-11-25'),
    (6, 'Fay', NULL, '8 Duke Avenue', 'Kunshan', '215316', '2005-06-08');

CREATE TABLE Course (
    cid TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    credits INTEGER NOT NULL CHECK (credits > 0)
);
INSERT INTO Course (cid, title, credits) VALUES
    ('CS101', 'Intro to Programming', 4),
    ('CS201', 'Data Structures', 4),
    ('MA101', 'Calculus', 4),
    ('MA201', 'Linear Algebra', 3),
    ('PH101', 'Mechanics', 3);

CREATE TABLE Takes (
    sid INTEGER REFERENCES Student (sid),
    cid TEXT REFERENCES Course (cid),
    grade TEXT CHECK (grade IN ('A', 'B', 'C', 'D', 'F')),
    PRIMARY KEY (sid, cid)
);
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

CREATE TABLE Instructor (
    iid INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    salary INTEGER NOT NULL
);
INSERT INTO Instructor (iid, name, salary) VALUES
    (1, 'Ivy', 9000),
    (2, 'Jon', 9500),
    (3, 'Kim', 8800),
    (4, 'Leo', 9200);

-- [account] The lock demonstration builds this table alone in a temporary file.
CREATE TABLE Account (
    id INTEGER PRIMARY KEY,
    balance INTEGER NOT NULL CHECK (balance >= 0)
);
INSERT INTO Account (id, balance) VALUES
    (1, 300),
    (2, 500),
    (3, 80);
