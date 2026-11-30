SELECT s.sname, t.grade
FROM Student s
JOIN Takes t ON t.sid = s.sid
WHERE t.cid = 'CS101'
ORDER BY s.sname;
