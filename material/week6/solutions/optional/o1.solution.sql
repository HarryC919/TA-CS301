SELECT s.sname,
       ROUND(SUM(c.credits * CASE t.grade
                                WHEN 'A' THEN 4 WHEN 'B' THEN 3 WHEN 'C' THEN 2
                                WHEN 'D' THEN 1 ELSE 0
                             END) * 1.0 / SUM(c.credits), 2) AS gpa
FROM Student s
JOIN Takes t  ON t.sid = s.sid
JOIN Course c ON c.cid = t.cid
WHERE t.grade IS NOT NULL
GROUP BY s.sid, s.sname
ORDER BY s.sid;
