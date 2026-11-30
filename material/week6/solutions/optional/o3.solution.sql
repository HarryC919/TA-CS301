SELECT cid, COUNT(*) AS enrollments
FROM Takes
GROUP BY cid
HAVING COUNT(*) = (
    SELECT MAX(n)
    FROM (SELECT COUNT(*) AS n FROM Takes GROUP BY cid)
)
ORDER BY cid;
