SELECT s.sid, s.sname, COUNT(t.cid) AS courses
FROM Student s
LEFT JOIN Takes t ON t.sid = s.sid
GROUP BY s.sid, s.sname
ORDER BY s.sid;
