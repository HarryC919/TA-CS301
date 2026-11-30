WITH counts AS (
    SELECT cid, COUNT(*) AS enrollments
    FROM Takes
    GROUP BY cid
)
SELECT cid, enrollments
FROM counts
WHERE enrollments = (SELECT MAX(enrollments) FROM counts)
ORDER BY cid;
