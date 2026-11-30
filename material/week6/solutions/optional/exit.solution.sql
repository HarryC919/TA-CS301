SELECT c.cid
FROM Course c
WHERE NOT EXISTS (
    SELECT *
    FROM Takes t
    JOIN Student s ON s.sid = t.sid
    WHERE t.cid = c.cid AND s.major = 'Math'
)
ORDER BY c.cid;
