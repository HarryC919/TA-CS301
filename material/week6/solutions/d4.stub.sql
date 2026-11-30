-- Bug 4. Majors with more than one student, and how many students each has.
SELECT major, COUNT(*) AS students
FROM Student
WHERE COUNT(*) > 1
GROUP BY major
ORDER BY major;
