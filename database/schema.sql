-- =====================================================
-- University Course Registration System - MySQL Schema
-- Multi-tenant: every table is scoped by tenant_id
-- =====================================================

CREATE DATABASE IF NOT EXISTS course_registration
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE course_registration;

-- ---------- Tenants (universities) ----------
CREATE TABLE tenants (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  name        VARCHAR(120) NOT NULL,
  code        VARCHAR(20)  NOT NULL UNIQUE,
  created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ---------- Users (students + admins), tenant scoped ----------
CREATE TABLE users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  tenant_id     INT NOT NULL,
  full_name     VARCHAR(120) NOT NULL,
  email         VARCHAR(150) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role          ENUM('student','admin') NOT NULL DEFAULT 'student',
  student_regno VARCHAR(40) NULL,
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_user_tenant_email (tenant_id, email),
  FOREIGN KEY (tenant_id) REFERENCES tenants(id)
);

-- ---------- Courses, tenant scoped ----------
CREATE TABLE courses (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  tenant_id     INT NOT NULL,
  course_code   VARCHAR(20) NOT NULL,
  title         VARCHAR(150) NOT NULL,
  credit_hours  INT NOT NULL DEFAULT 3,
  max_seats     INT NOT NULL DEFAULT 50,
  semester      VARCHAR(30) NOT NULL,
  created_by    INT NULL,
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_course (tenant_id, course_code),
  FOREIGN KEY (tenant_id) REFERENCES tenants(id)
);

-- ---------- Registrations ----------
CREATE TABLE registrations (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  tenant_id   INT NOT NULL,
  student_id  INT NOT NULL,
  course_id   INT NOT NULL,
  status      ENUM('registered','dropped') NOT NULL DEFAULT 'registered',
  registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_active_reg (student_id, course_id, status),
  FOREIGN KEY (tenant_id)  REFERENCES tenants(id),
  FOREIGN KEY (student_id) REFERENCES users(id),
  FOREIGN KEY (course_id)  REFERENCES courses(id)
);

-- ---------- Seed tenants ----------
INSERT INTO tenants (name, code) VALUES
  ('University of Engineering', 'UE'),
  ('National Science College', 'NSC');

-- =====================================================
-- DATABASE IS LOCKED BY DEFAULT:
-- 1. Run these GRANTs manually as root (one time, keeps
--    the DB locked to a dedicated authenticated user).
-- 2. Credentials live ONLY in the backend .env file.
-- 3. The connection is unlocked ONLY through backend code
--    (backend/config/db.py). The frontend never touches
--    the database directly.
-- =====================================================
-- CREATE USER 'course_app_user'@'localhost' IDENTIFIED BY '<from .env>';
-- GRANT SELECT, INSERT, UPDATE, DELETE ON course_registration.* TO 'course_app_user'@'localhost';
-- FLUSH PRIVILEGES;
