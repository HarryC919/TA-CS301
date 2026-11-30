SELECT s.sname
FROM Student s
WHERE NOT EXISTS (
    SELECT *
    FROM Student t
    WHERE t.sid >= 5 AND t.major = s.major
)
ORDER BY s.sid;
