#!/usr/bin/env bash
# setup.sh - Codespaces/Docker first-run bootstrap:
#   1. install the only Python dependency
#   2. create .env configured for the containerized MySQL (if missing)
#   3. create the schema + locked DB user + demo data (scripts/init_db.py)
set -e
cd "$(dirname "$0")/.."

echo "==> Installing Python dependencies"
pip install -r requirements.txt

if [ ! -f .env ]; then
  echo "==> Creating .env for the containerized MySQL"
  cp .env.example .env
  sed -i 's/^DB_HOST=.*/DB_HOST=db/' .env
  sed -i 's/^DB_USER=.*/DB_USER=course_app/' .env
  sed -i 's/^DB_PASSWORD=.*/DB_PASSWORD=change_this_strong_password/' .env
else
  echo "==> .env already exists, keeping it"
fi

echo "==> Initializing MySQL (schema, locked user, demo data)"
python scripts/init_db.py

echo ""
echo "Setup complete. Start the app with:  python run.py"
