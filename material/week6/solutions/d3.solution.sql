SELECT sname
FROM Student
WHERE sid NOT IN (
    SELECT t.sid
    FROM Takes t
    JOIN Course c ON c.cid = t.cid
    WHERE c.dept = 'CS'
)
ORDER BY sname;
