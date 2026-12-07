BEGIN;
UPDATE Takes SET grade = 'A' WHERE sid = 3 AND cid = 'CS201';
SELECT sid, cid, grade FROM Takes WHERE sid = 3 AND cid = 'CS201';
ROLLBACK;
SELECT sid, cid, grade FROM Takes WHERE sid = 3 AND cid = 'CS201';
