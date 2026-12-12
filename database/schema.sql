-- ============================================================
-- Course Registration System - MySQL schema
-- Executed automatically by database/setup_database.py
-- ============================================================

CREATE TABLE IF NOT EXISTS tenants (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(120) NOT NULL,
    code        VARCHAR(20)  NOT NULL UNIQUE,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS users (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    tenant_id      INT          NOT NULL,
    full_name      VARCHAR(120) NOT NULL,
    email          VARCHAR(160) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    role           ENUM('student','admin') NOT NULL DEFAULT 'student',
    student_number VARCHAR(40)  NULL,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_users_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenants(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS courses (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    tenant_id   INT          NOT NULL,
    course_code VARCHAR(20)  NOT NULL,
    title       VARCHAR(160) NOT NULL,
    description TEXT         NULL,
    credits     INT          NOT NULL DEFAULT 3,
    capacity    INT          NOT NULL DEFAULT 30,
    instructor  VARCHAR(120) NULL,
    schedule    VARCHAR(120) NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_courses_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenants(id),
    CONSTRAINT uq_course_per_tenant
        UNIQUE (tenant_id, course_code)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS registrations (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    tenant_id      INT NOT NULL,
    user_id        INT NOT NULL,
    course_id      INT NOT NULL,
    status         ENUM('registered','dropped') NOT NULL DEFAULT 'registered',
    registered_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_registrations_tenant
        FOREIGN KEY (tenant_id) REFERENCES tenants(id),
    CONSTRAINT fk_registrations_user
        FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT fk_registrations_course
        FOREIGN KEY (course_id) REFERENCES courses(id),
    CONSTRAINT uq_registration_per_course
        UNIQUE (user_id, course_id)
) ENGINE=InnoDB;

CREATE INDEX idx_users_tenant   ON users (tenant_id);
CREATE INDEX idx_courses_tenant ON courses (tenant_id);
CREATE INDEX idx_regs_user      ON registrations (user_id, status);
CREATE INDEX idx_regs_course    ON registrations (course_id, status);
