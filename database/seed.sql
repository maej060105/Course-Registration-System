-- ============================================================
-- Course Registration System - seed data
-- Executed automatically by database/setup_database.py
-- Admin accounts are created in code (hashed passwords), never here.
-- ============================================================

INSERT INTO tenants (name, code) VALUES
    ('School of Engineering', 'ENG'),
    ('School of Business',    'BUS')
ON DUPLICATE KEY UPDATE name = VALUES(name);

INSERT INTO courses (tenant_id, course_code, title, description, credits, capacity, instructor, schedule)
SELECT t.id, c.course_code, c.title, c.description, c.credits, c.capacity, c.instructor, c.schedule
FROM tenants t
JOIN (
    SELECT 'ENG' AS tenant_code, 'CS101' AS course_code, 'Introduction to Programming' AS title,
           'Fundamentals of programming using Python.' AS description, 3 AS credits, 40 AS capacity,
           'Dr. Alan Turing' AS instructor, 'Mon/Wed 09:00-10:30' AS schedule
    UNION ALL SELECT 'ENG', 'CS220', 'Database Systems', 'Relational databases, SQL, normalization and transactions.', 4, 35, 'Dr. Grace Hopper', 'Tue/Thu 11:00-12:30'
    UNION ALL SELECT 'ENG', 'EE150', 'Digital Logic Design', 'Boolean algebra, combinational and sequential circuits.', 3, 30, 'Dr. Claude Shannon', 'Mon/Fri 13:00-14:30'
    UNION ALL SELECT 'BUS', 'BA101', 'Principles of Management', 'Core concepts of planning, organizing and leading.', 3, 50, 'Dr. Peter Drucker', 'Mon/Wed 10:00-11:30'
    UNION ALL SELECT 'BUS', 'ACC210', 'Financial Accounting', 'Preparation and analysis of financial statements.', 4, 45, 'Dr. Luca Pacioli', 'Tue/Thu 09:00-10:30'
) c ON c.tenant_code = t.code
ON DUPLICATE KEY UPDATE title = VALUES(title);
