SELECT DISTINCT s.sname
FROM Student s
JOIN Takes t  ON t.sid = s.sid
JOIN Course c ON c.cid = t.cid
WHERE c.dept = 'CS';
