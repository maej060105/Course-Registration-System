-- ============================================================
-- 01_schema.sql - Tables for the Course Registration System
-- Run after 00_setup.sql:
--   mysql -u root -p course_registration < database/01_schema.sql
--
-- Multi-tenancy model (two levels):
--   institutions (tenants)  ->  departments (inside each tenant)
-- Every domain row carries institution_id, and every query in the
-- Python controller layer is scoped by the tenant of the logged-in
-- user, so tenants cannot see each other's data.
-- ============================================================

USE course_registration;

-- ---------- Tenants (level 1) ----------
CREATE TABLE IF NOT EXISTS institutions (
    id          INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    code        VARCHAR(20)  NOT NULL UNIQUE,
    name        VARCHAR(120) NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------- Departments (level 2, inside a tenant) ----------
CREATE TABLE IF NOT EXISTS departments (
    id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    institution_id INT UNSIGNED NOT NULL,
    code           VARCHAR(20)  NOT NULL,
    name           VARCHAR(120) NOT NULL,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_dept (institution_id, code),
    CONSTRAINT fk_dept_inst FOREIGN KEY (institution_id)
        REFERENCES institutions(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------- Users: admins and students of one tenant ----------
CREATE TABLE IF NOT EXISTS users (
    id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    institution_id INT UNSIGNED NOT NULL,
    department_id  INT UNSIGNED NULL,
    role           ENUM('admin','student') NOT NULL,
    full_name      VARCHAR(120) NOT NULL,
    email          VARCHAR(160) NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,
    is_active      TINYINT(1) NOT NULL DEFAULT 1,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_email (institution_id, email),
    CONSTRAINT fk_user_inst FOREIGN KEY (institution_id)
        REFERENCES institutions(id) ON DELETE CASCADE,
    CONSTRAINT fk_user_dept FOREIGN KEY (department_id)
        REFERENCES departments(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------- Courses (scoped to tenant + department) ----------
CREATE TABLE IF NOT EXISTS courses (
    id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    institution_id INT UNSIGNED NOT NULL,
    department_id  INT UNSIGNED NOT NULL,
    code           VARCHAR(20)  NOT NULL,
    title          VARCHAR(160) NOT NULL,
    credit_hours   TINYINT UNSIGNED NOT NULL DEFAULT 3,
    capacity       SMALLINT UNSIGNED NOT NULL DEFAULT 30,
    instructor     VARCHAR(120) NULL,
    meeting_days   VARCHAR(40)  NOT NULL DEFAULT 'Mon,Wed',
    start_time     TIME NOT NULL DEFAULT '09:00:00',
    end_time       TIME NOT NULL DEFAULT '10:30:00',
    is_active      TINYINT(1) NOT NULL DEFAULT 1,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_course (institution_id, code),
    CONSTRAINT fk_course_inst FOREIGN KEY (institution_id)
        REFERENCES institutions(id) ON DELETE CASCADE,
    CONSTRAINT fk_course_dept FOREIGN KEY (department_id)
        REFERENCES departments(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------- Registrations (student <-> course) ----------
CREATE TABLE IF NOT EXISTS registrations (
    id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    student_id    INT UNSIGNED NOT NULL,
    course_id     INT UNSIGNED NOT NULL,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_reg (student_id, course_id),
    CONSTRAINT fk_reg_student FOREIGN KEY (student_id)
        REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_reg_course FOREIGN KEY (course_id)
        REFERENCES courses(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------- Server-side sessions (login tokens) ----------
CREATE TABLE IF NOT EXISTS sessions (
    token      VARCHAR(64) PRIMARY KEY,
    user_id    INT UNSIGNED NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,
    CONSTRAINT fk_sess_user FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE INDEX idx_sess_expiry ON sessions (expires_at);
CREATE INDEX idx_reg_course  ON registrations (course_id);
