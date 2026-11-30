SELECT major, COUNT(*) AS students
FROM Student
GROUP BY major
HAVING COUNT(*) > 1
ORDER BY major;
