-- ============================================================
-- 02_seed.sql - Demo data (two tenants, two-level multi-tenancy)
--   mysql -u root -p course_registration < database/02_seed.sql
--
-- Demo logins (passwords are pre-hashed with the app's PBKDF2
-- scheme; never store plaintext passwords):
--   Institution FAST (code FAST):
--     admin   -> admin@fast.edu    / Admin@123
--     student -> ali@fast.edu      / Student@123
--   Institution NUCES (code NUCES):
--     admin   -> admin@nuces.edu   / Admin@123
--     student -> sara@nuces.edu    / Student@123
-- ============================================================

USE course_registration;

-- ---------- Tenants ----------
INSERT INTO institutions (code, name) VALUES
    ('FAST',  'FAST National University'),
    ('NUCES', 'National University of Computer Sciences')
ON DUPLICATE KEY UPDATE name = VALUES(name);

-- ---------- Departments per tenant ----------
INSERT INTO departments (institution_id, code, name)
SELECT i.id, d.code, d.name
FROM institutions i
JOIN (
    SELECT 'FAST'  AS inst, 'CS'   AS code, 'Computer Science'      AS name
    UNION ALL SELECT 'FAST',  'EE',  'Electrical Engineering'
    UNION ALL SELECT 'NUCES', 'CS',  'Computer Science'
    UNION ALL SELECT 'NUCES', 'BBA', 'Business Administration'
) d ON d.inst = i.code
ON DUPLICATE KEY UPDATE name = VALUES(name);

-- ---------- Admins ----------
INSERT INTO users (institution_id, role, full_name, email, password_hash)
SELECT i.id, 'admin', 'System Administrator', 'admin@fast.edu',
    'pbkdf2_sha256$120000$4831e27c0851c2c6cc790f700380ef20$58c30afc674a5d0b6c63e0ff613e3d506bff2f197d0d0d0b0f8d7ba1969e1741'
FROM institutions i WHERE i.code = 'FAST'
ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash);

INSERT INTO users (institution_id, role, full_name, email, password_hash)
SELECT i.id, 'admin', 'System Administrator', 'admin@nuces.edu',
    'pbkdf2_sha256$120000$4831e27c0851c2c6cc790f700380ef20$58c30afc674a5d0b6c63e0ff613e3d506bff2f197d0d0d0b0f8d7ba1969e1741'
FROM institutions i WHERE i.code = 'NUCES'
ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash);

-- ---------- Students ----------
INSERT INTO users (institution_id, department_id, role, full_name, email, password_hash)
SELECT i.id, d.id, 'student', 'Ali Raza', 'ali@fast.edu',
    'pbkdf2_sha256$120000$99f5df71c5dac9f49a99c6b158f8cfe1$20780c97f504629928db75b55a1ccc90eaabadd4653d0496b5db3b60e3074cbb'
FROM institutions i JOIN departments d ON d.institution_id = i.id AND d.code = 'CS'
WHERE i.code = 'FAST'
ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash);

INSERT INTO users (institution_id, department_id, role, full_name, email, password_hash)
SELECT i.id, d.id, 'student', 'Sara Khan', 'sara@nuces.edu',
    'pbkdf2_sha256$120000$99f5df71c5dac9f49a99c6b158f8cfe1$20780c97f504629928db75b55a1ccc90eaabadd4653d0496b5db3b60e3074cbb'
FROM institutions i JOIN departments d ON d.institution_id = i.id AND d.code = 'CS'
WHERE i.code = 'NUCES'
ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash);

-- ---------- Courses per tenant ----------
INSERT INTO courses (institution_id, department_id, code, title, credit_hours, capacity, instructor, meeting_days, start_time, end_time)
SELECT i.id, d.id, c.code, c.title, c.credits, c.capacity, c.instructor, c.days, c.start_t, c.end_t
FROM institutions i
JOIN departments d ON d.institution_id = i.id AND d.code = c.dept
JOIN (
    SELECT 'FAST' AS inst, 'CS' AS dept, 'CS101' AS code, 'Introduction to Programming' AS title,
           3 AS credits, 40 AS capacity, 'Dr. Ahmed' AS instructor, 'Mon,Wed' AS days, '09:00:00' AS start_t, '10:30:00' AS end_t
    UNION ALL SELECT 'FAST', 'CS', 'CS201', 'Data Structures', 4, 35, 'Dr. Bilal', 'Tue,Thu', '09:00:00', '10:30:00'
    UNION ALL SELECT 'FAST', 'CS', 'CS301', 'Database Systems', 3, 30, 'Dr. Hina', 'Mon,Wed', '11:00:00', '12:30:00'
    UNION ALL SELECT 'FAST', 'EE', 'EE101', 'Circuit Analysis', 3, 50, 'Dr. Owais', 'Tue,Thu', '11:00:00', '12:30:00'
    UNION ALL SELECT 'NUCES', 'CS', 'CS101', 'Programming Fundamentals', 3, 45, 'Dr. Naveed', 'Mon,Wed', '09:00:00', '10:30:00'
    UNION ALL SELECT 'NUCES', 'CS', 'CS210', 'Operating Systems', 4, 30, 'Dr. Sadia', 'Tue,Thu', '13:00:00', '14:30:00'
    UNION ALL SELECT 'NUCES', 'BBA', 'BBA101', 'Principles of Management', 3, 60, 'Dr. Kamran', 'Mon,Wed', '09:00:00', '10:30:00'
) c ON c.inst = i.code
ON DUPLICATE KEY UPDATE title = VALUES(title);
