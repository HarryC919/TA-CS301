-- sid alone is the key: a student appears at most once.
-- NOT NULL: a student must have an advisor.
CREATE TABLE Advisor (
    sid INTEGER PRIMARY KEY REFERENCES Student (sid),
    iid INTEGER NOT NULL REFERENCES Instructor (iid)
);
