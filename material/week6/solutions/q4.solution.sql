SELECT c.dept, COUNT(*) AS enrollments, COUNT(DISTINCT t.sid) AS students
FROM Takes t
JOIN Course c ON c.cid = t.cid
GROUP BY c.dept
HAVING COUNT(DISTINCT t.sid) >= 4;
