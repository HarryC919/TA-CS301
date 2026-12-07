-- Optional practice 1. The role names become the attribute names.
CREATE TABLE Prereq (
    course_id TEXT REFERENCES Course (cid),
    prereq_id TEXT REFERENCES Course (cid),
    PRIMARY KEY (course_id, prereq_id),
    CHECK (course_id <> prereq_id)
);
