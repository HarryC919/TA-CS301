CREATE TABLE Takes (
    sid   INTEGER REFERENCES Student (sid),
    cid   TEXT    REFERENCES Course (cid),
    grade TEXT    CHECK (grade IN ('A', 'B', 'C', 'D', 'F')),
    PRIMARY KEY (sid, cid)
);
