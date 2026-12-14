-- =====================================================
-- Hotel Reservation System - MySQL Schema
-- Multi-tenant: every table is scoped by tenant_id
-- =====================================================

CREATE DATABASE IF NOT EXISTS hotel_reservation
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE hotel_reservation;

-- ---------- Tenants (hotels) ----------
CREATE TABLE tenants (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  name        VARCHAR(120) NOT NULL,
  code        VARCHAR(20)  NOT NULL UNIQUE,
  city        VARCHAR(80)  NOT NULL,
  created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ---------- Users (guests + admins), tenant scoped ----------
CREATE TABLE users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  tenant_id     INT NOT NULL,
  full_name     VARCHAR(120) NOT NULL,
  email         VARCHAR(150) NOT NULL,
  phone         VARCHAR(30)  NULL,
  password_hash VARCHAR(255) NOT NULL,
  role          ENUM('guest','admin') NOT NULL DEFAULT 'guest',
  created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_user_tenant_email (tenant_id, email),
  FOREIGN KEY (tenant_id) REFERENCES tenants(id)
);

-- ---------- Rooms, tenant scoped ----------
CREATE TABLE rooms (
  id              INT AUTO_INCREMENT PRIMARY KEY,
  tenant_id       INT NOT NULL,
  room_number     VARCHAR(10) NOT NULL,
  room_type       VARCHAR(50) NOT NULL,
  price_per_night DECIMAL(10,2) NOT NULL,
  capacity        INT NOT NULL DEFAULT 2,
  status          ENUM('available','maintenance') NOT NULL DEFAULT 'available',
  created_by      INT NULL,
  created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_room (tenant_id, room_number),
  FOREIGN KEY (tenant_id) REFERENCES tenants(id)
);

-- ---------- Reservations ----------
CREATE TABLE reservations (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  tenant_id   INT NOT NULL,
  guest_id    INT NOT NULL,
  room_id     INT NOT NULL,
  check_in    DATE NOT NULL,
  check_out   DATE NOT NULL,
  nights      INT NOT NULL,
  total_price DECIMAL(10,2) NOT NULL,
  status      ENUM('booked','cancelled') NOT NULL DEFAULT 'booked',
  created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (tenant_id) REFERENCES tenants(id),
  FOREIGN KEY (guest_id)  REFERENCES users(id),
  FOREIGN KEY (room_id)   REFERENCES rooms(id)
);

-- ---------- Seed tenants (hotels) ----------
INSERT INTO tenants (name, code, city) VALUES
  ('Grand Palace Hotel', 'GPH', 'Lahore'),
  ('Seaview Resort',     'SVR', 'Karachi');

-- =====================================================
-- DATABASE IS LOCKED BY DEFAULT:
-- 1. Run these GRANTs manually as root (one time, keeps
--    the DB locked to a dedicated authenticated user).
-- 2. Credentials live ONLY in the backend .env file.
-- 3. The connection is unlocked ONLY through backend code
--    (backend/config/db.py). The frontend never touches
--    the database directly.
-- =====================================================
-- CREATE USER 'hotel_app_user'@'localhost' IDENTIFIED BY '<from .env>';
-- GRANT SELECT, INSERT, UPDATE, DELETE ON hotel_reservation.* TO 'hotel_app_user'@'localhost';
-- FLUSH PRIVILEGES;
