# Deploying on PythonAnywhere (free tier)

PythonAnywhere free accounts cannot listen on custom ports, so the project
ships a WSGI adapter (`backend/wsgi.py`) that exposes the same route table
and controllers as `backend/app.py`. No code logic changes are needed.

## 1. Push the project to GitHub first

```bash
git init && git add . && git commit -m "Course registration system"
git branch -M main
git remote add origin https://github.com/<USERNAME>/course-registration.git
git push -u origin main
```

## 2. PythonAnywhere account + database

1. Sign up at pythonanywhere.com (free "Beginner" account).
2. Go to the **Databases** tab → set a MySQL password → note:
   - Host: `<USERNAME>.mysql.pythonanywhere-services.com`
   - Database name: `<USERNAME>$default` (free tier gives one DB)
   - User: `<USERNAME>`

## 3. Create the tables

Open a **MySQL console** (Consoles tab) and run:

```sql
USE <USERNAME>$default;
```

Then paste the contents of `database/schema.sql` **without** the first two
lines (`CREATE DATABASE` / `USE course_registration`).

## 4. Clone and configure (Bash console)

```bash
cd ~
git clone https://github.com/<USERNAME>/course-registration.git
cd course-registration
pip3.10 install --user pymysql python-dotenv cryptography
```

Create `.env` in the project root (`nano .env`):

```
DB_HOST=<USERNAME>.mysql.pythonanywhere-services.com
DB_PORT=3306
DB_NAME=<USERNAME>$default
DB_USER=<USERNAME>
DB_PASSWORD=<your mysql password>
JWT_SECRET=<long random string>
PORT=5000
```

Seed the admin:

```bash
cd ~/course-registration/database
python3.10 seed_admin.py
```

## 5. Create the web app

1. **Web** tab → **Add a new web app** → **Manual configuration** → **Python 3.10**.
2. Source code: `/home/<USERNAME>/course-registration`
3. Under **Code**, edit the **WSGI configuration file** and replace its content with:

```python
import sys
sys.path.insert(0, "/home/<USERNAME>/course-registration/backend")
from wsgi import application
```

4. (Optional, faster static files) Add static file mappings under **Static files**:

| URL          | Directory                                        |
|--------------|--------------------------------------------------|
| `/css/`      | `/home/<USERNAME>/course-registration/frontend/css` |
| `/js/`       | `/home/<USERNAME>/course-registration/frontend/js`  |
| `/components/` | `/home/<USERNAME>/course-registration/frontend/components` |

5. Click **Reload**.

## 6. Done

Open `https://<USERNAME>.pythonanywhere.com` and log in with
`admin@ue.edu` / `Admin@123`.

Notes:
- The frontend API layer (`frontend/js/api.js`) already uses a relative
  `/api` path, so it works unchanged on PythonAnywhere and locally.
- Free web apps run for 3 months per cycle — click **Run until 3 months from
  today** on the Web tab to extend.
