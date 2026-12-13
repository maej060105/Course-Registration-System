-- ============================================================
-- 00_setup.sql - Locks the database down
-- Run ONCE as MySQL root:  mysql -u root -p < database/00_setup.sql
--
-- Creates the application database and a DEDICATED, LOCKED MySQL
-- user that can only touch this one database. The credentials
-- below must match DB_USER / DB_PASSWORD in your `.env` file.
-- The application unlocks (authenticates with) this user purely
-- through code, by reading the `.env` file - credentials are
-- never written in source code.
-- ============================================================

CREATE DATABASE IF NOT EXISTS course_registration
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Remove the user if it already exists so the password below wins
DROP USER IF EXISTS 'course_app'@'localhost';
DROP USER IF EXISTS 'course_app'@'127.0.0.1';
DROP USER IF EXISTS 'course_app'@'%';

-- Dedicated least-privilege user: no DDL, no root, only this schema.
-- The '%' host entry covers container/Codespaces setups where the app
-- connects from another machine; 'localhost' covers plain local installs.
CREATE USER 'course_app'@'localhost' IDENTIFIED BY 'change_this_strong_password';
CREATE USER 'course_app'@'127.0.0.1' IDENTIFIED BY 'change_this_strong_password';
CREATE USER 'course_app'@'%' IDENTIFIED BY 'change_this_strong_password';

GRANT SELECT, INSERT, UPDATE, DELETE ON course_registration.* TO 'course_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON course_registration.* TO 'course_app'@'127.0.0.1';
GRANT SELECT, INSERT, UPDATE, DELETE ON course_registration.* TO 'course_app'@'%';

-- Lock it down further: limit simultaneous connections from the app user
ALTER USER 'course_app'@'localhost' WITH MAX_USER_CONNECTIONS 20;
ALTER USER 'course_app'@'127.0.0.1' WITH MAX_USER_CONNECTIONS 20;
ALTER USER 'course_app'@'%' WITH MAX_USER_CONNECTIONS 20;

FLUSH PRIVILEGES;
