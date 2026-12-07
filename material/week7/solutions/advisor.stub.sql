-- Exercise 1, part 3. Every student has exactly one advisor;
-- an instructor may advise many students.
-- This table runs, but it does not enforce those rules yet.
CREATE TABLE Advisor (
    sid INTEGER REFERENCES Student (sid),
    iid INTEGER REFERENCES Instructor (iid)
);
