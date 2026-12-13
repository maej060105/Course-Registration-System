#!/usr/bin/env bash
# One-time Codespace setup: install + start MariaDB, import schema,
# create the locked app user, write .env, install deps, seed admin.
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v mariadbd >/dev/null 2>&1 && ! command -v mysqld >/dev/null 2>&1; then
  sudo apt-get update -q
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -yq mariadb-server
fi
sudo service mariadb start 2>/dev/null || sudo service mysql start 2>/dev/null || (sudo mysqld_safe >/tmp/mysqld.log 2>&1 & sleep 8)

# Reuse the DB password if .env already exists, else generate one
if [ -f .env ]; then
  DB_PASS=$(grep '^DB_PASSWORD=' .env | cut -d= -f2-)
  JWT_SECRET=$(grep '^JWT_SECRET=' .env | cut -d= -f2-)
fi
DB_PASS=${DB_PASS:-$(python3 -c "import secrets; print(secrets.token_urlsafe(16))")}
JWT_SECRET=${JWT_SECRET:-$(python3 -c "import secrets; print(secrets.token_hex(32))")}

# Import schema (only first time; schema.sql seeds the tenants table too)
if ! sudo mysql -e "DESCRIBE course_registration.tenants" >/dev/null 2>&1; then
  sudo mysql < database/schema.sql
fi

# Locked, least-privilege application user (unlocked only through backend code)
sudo mysql <<SQL
CREATE USER IF NOT EXISTS 'course_app_user'@'localhost' IDENTIFIED BY '${DB_PASS}';
ALTER USER 'course_app_user'@'localhost' IDENTIFIED BY '${DB_PASS}';
GRANT SELECT, INSERT, UPDATE, DELETE ON course_registration.* TO 'course_app_user'@'localhost';
FLUSH PRIVILEGES;
SQL

cat > .env <<ENVFILE
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=course_registration
DB_USER=course_app_user
DB_PASSWORD=${DB_PASS}
JWT_SECRET=${JWT_SECRET}
PORT=5000
ENVFILE

python3 -m pip install --user -q -r backend/requirements.txt \
  || python3 -m pip install --user -q --break-system-packages -r backend/requirements.txt

python3 database/seed_admin.py
echo "Setup complete. Admin login: admin@ue.edu / Admin@123"
