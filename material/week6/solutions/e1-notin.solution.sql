SELECT cid
FROM Course
WHERE cid NOT IN (SELECT cid FROM Takes);
