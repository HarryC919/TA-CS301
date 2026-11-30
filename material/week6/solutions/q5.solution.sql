SELECT s.sname
FROM Student s
WHERE NOT EXISTS (
    SELECT *
    FROM Takes t
    JOIN Course c ON c.cid = t.cid
    WHERE t.sid = s.sid AND c.dept = 'CS'
)
ORDER BY s.sname;
