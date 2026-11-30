SELECT DISTINCT a.sname AS first, b.sname AS second
FROM Takes x
JOIN Takes y   ON y.cid = x.cid AND x.sid < y.sid
JOIN Student a ON a.sid = x.sid
JOIN Student b ON b.sid = y.sid
ORDER BY a.sid, b.sid;
