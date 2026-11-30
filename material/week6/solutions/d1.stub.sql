-- Bug 1. Enrollments that are still in progress (no grade yet).
SELECT *
FROM Takes
WHERE grade = NULL;
