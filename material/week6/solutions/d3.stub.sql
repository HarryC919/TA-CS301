-- Bug 3. Q5 again: students who took no CS course.
SELECT DISTINCT s.sname
FROM Student s
JOIN Takes t  ON t.sid = s.sid
JOIN Course c ON c.cid = t.cid
WHERE c.dept <> 'CS'
ORDER BY s.sname;
