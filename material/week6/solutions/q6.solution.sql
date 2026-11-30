WITH per_student AS (
    SELECT s.sid, s.sname, COUNT(t.cid) AS courses
    FROM Student s
    LEFT JOIN Takes t ON t.sid = s.sid
    GROUP BY s.sid, s.sname
)
SELECT sname, courses
FROM per_student
WHERE courses > (SELECT AVG(courses) FROM per_student)
ORDER BY sid;
