# Library Information System — DBMS Project

**Student:** Hritik Kumar  
**Frontend:** HTML, CSS, JavaScript  
**Backend:** Python FastAPI  
**Database:** MySQL 8.0

A runnable academic demo with book catalogue, member registration, issue/return, overdue/fine reporting, and sample data.

## Requirements
- Python 3.10+
- MySQL Server 8.0+
- VS Code (recommended)

## 1. Create the MySQL database

**Warning:** The schema resets existing tables in `library_db`. Use a separate disposable local demo database, never an existing database with real records.
1. Start MySQL Server.
2. Open MySQL Workbench (or MySQL command line).
3. Open `database/schema.sql` and run the entire script.
   - It creates database `library_db`, tables, and sample records.
   - Demo data includes books, members, a librarian, and issue/return examples.

## 2. Configure the backend
Open a terminal in this project folder:

### Windows PowerShell
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation, run commands using `.\.venv\Scripts\python.exe` or use Command Prompt and `.venv\Scripts\activate.bat`.

Edit `.env` and enter your MySQL username/password:
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=library_db
```
If your MySQL root account has no password, leave `DB_PASSWORD=` blank.

## 3. Run the app
From the project folder, with the virtual environment active:
```powershell
uvicorn app.main:app --reload
```
Open:
- App: http://127.0.0.1:8000
- Interactive API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/health

FastAPI serves the frontend, so you do not need to run a separate frontend server.

## Demo login
This academic demo opens directly to the dashboard; it does not implement real user authentication. Do not expose it to the public internet. A production system should add hashed passwords, sessions/JWT, role-based permissions, CSRF protections, backups, and audit logs.

## Features
- Dashboard counts and recent issues
- Search books by title, ISBN, author, or category
- Add and delete books
- Register members
- Issue books (checks availability and prevents a duplicate active issue for the same member/book)
- Return books and calculate a demo fine of ₹5 per overdue day
- Active and overdue issue reports
- Demo sample data in `database/schema.sql`

## Troubleshooting
- **Access denied:** Check `DB_USER` and `DB_PASSWORD` in `.env`.
- **Can't connect to MySQL:** Ensure MySQL service is running and `DB_PORT` is correct.
- **Unknown database:** Run `database/schema.sql` in MySQL Workbench.
- **Module not found:** Activate the virtual environment and run `pip install -r requirements.txt`.
- **Port already in use:** Run `uvicorn app.main:app --reload --port 8001`, then open port 8001.
