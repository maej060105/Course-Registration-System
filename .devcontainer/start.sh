#!/usr/bin/env bash
# Runs on every Codespace start: ensure MySQL is up, (re)start the backend.
cd "$(dirname "$0")/.."
sudo service mariadb start 2>/dev/null || sudo service mysql start 2>/dev/null || (sudo mysqld_safe >/tmp/mysqld.log 2>&1 & sleep 8)
pkill -f "python3 app.py" 2>/dev/null || true
nohup python3 backend/app.py >/tmp/app.log 2>&1 &
sleep 1
echo "App starting on port 5000 (log: /tmp/app.log)"
