-- Bug 2. Q3 again: courses per student, including students with none.
SELECT s.sid, s.sname, COUNT(*) AS courses
FROM Student s
LEFT JOIN Takes t ON t.sid = s.sid
GROUP BY s.sid, s.sname
ORDER BY s.sid;
