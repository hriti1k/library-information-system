import os
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Optional

import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="Library Information System API", version="1.0.0",
              description="Academic DBMS project by Hritik Kumar")
app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")


def get_connection():
    try:
        return mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "library_db"),
        )
    except Error as exc:
        raise HTTPException(status_code=503, detail=f"MySQL connection failed. Check .env and schema.sql. ({exc})")


def fetch_all(sql, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        rows = cur.fetchall()
        return [serialize(row) for row in rows]
    except Error as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        conn.close()


def serialize(value):
    if isinstance(value, dict):
        return {k: serialize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [serialize(v) for v in value]
    if isinstance(value, (date,)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def execute(sql, params=()):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid, cur.rowcount
    except Error as exc:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        conn.close()


class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    isbn: Optional[str] = Field(default=None, max_length=20)
    category_id: Optional[int] = None
    publisher_id: Optional[int] = None
    publication_year: Optional[int] = Field(default=None, ge=1000, le=2155)
    total_copies: int = Field(default=1, ge=1, le=10000)


class MemberCreate(BaseModel):
    member_name: str = Field(min_length=1, max_length=150)
    member_no: str = Field(min_length=1, max_length=50)
    email: Optional[str] = None
    phone: Optional[str] = None
    member_type: str = Field(default="Student", pattern="^(Student|Faculty|Staff)$")


class IssueCreate(BaseModel):
    book_id: int
    member_id: int
    due_date: date


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/api/health")
def health():
    conn = get_connection()
    conn.close()
    return {"status": "ok", "database": "connected"}


@app.get("/api/dashboard")
def dashboard():
    counts = fetch_all("""
      SELECT
        (SELECT COUNT(*) FROM books) AS total_titles,
        (SELECT COALESCE(SUM(total_copies),0) FROM books) AS total_copies,
        (SELECT COALESCE(SUM(available_copies),0) FROM books) AS available_copies,
        (SELECT COUNT(*) FROM members) AS total_members,
        (SELECT COUNT(*) FROM book_issues WHERE issue_status='Issued') AS active_issues,
        (SELECT COUNT(*) FROM book_issues WHERE issue_status='Issued' AND due_date < CURRENT_DATE) AS overdue
    """)[0]
    counts["recent_issues"] = fetch_all("""
      SELECT i.issue_id, b.title, m.member_name, i.issue_date, i.due_date, i.issue_status
      FROM book_issues i JOIN books b ON b.book_id=i.book_id
      JOIN members m ON m.member_id=i.member_id
      ORDER BY i.issue_id DESC LIMIT 6
    """)
    return counts


@app.get("/api/books")
def books(search: str = Query(default="", max_length=100)):
    term = f"%{search.strip()}%"
    return fetch_all("""
      SELECT b.book_id,b.title,b.isbn,b.publication_year,b.total_copies,b.available_copies,
             c.category_name, p.publisher_name,
             GROUP_CONCAT(DISTINCT a.author_name ORDER BY a.author_name SEPARATOR ', ') AS authors
      FROM books b
      LEFT JOIN categories c ON c.category_id=b.category_id
      LEFT JOIN publishers p ON p.publisher_id=b.publisher_id
      LEFT JOIN book_authors ba ON ba.book_id=b.book_id
      LEFT JOIN authors a ON a.author_id=ba.author_id
      WHERE b.title LIKE %s OR b.isbn LIKE %s OR c.category_name LIKE %s OR a.author_name LIKE %s
      GROUP BY b.book_id
      ORDER BY b.book_id DESC
    """, (term, term, term, term))


@app.post("/api/books", status_code=201)
def add_book(book: BookCreate):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""INSERT INTO books(title,isbn,category_id,publisher_id,publication_year,total_copies,available_copies)
                       VALUES(%s,%s,%s,%s,%s,%s,%s)""",
                    (book.title.strip(), book.isbn or None, book.category_id, book.publisher_id,
                     book.publication_year, book.total_copies, book.total_copies))
        conn.commit()
        return {"message": "Book added successfully", "book_id": cur.lastrowid}
    except Error as exc:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        conn.close()


@app.delete("/api/books/{book_id}")
def delete_book(book_id: int):
    active = fetch_all("SELECT COUNT(*) AS n FROM book_issues WHERE book_id=%s AND issue_status='Issued'", (book_id,))[0]["n"]
    if active:
        raise HTTPException(status_code=409, detail="This book has an active issue and cannot be deleted.")
    _, rows = execute("DELETE FROM books WHERE book_id=%s", (book_id,))
    if not rows:
        raise HTTPException(status_code=404, detail="Book not found")
    return {"message": "Book deleted"}


@app.get("/api/categories")
def categories():
    return fetch_all("SELECT category_id,category_name FROM categories ORDER BY category_name")


@app.get("/api/publishers")
def publishers():
    return fetch_all("SELECT publisher_id,publisher_name FROM publishers ORDER BY publisher_name")


@app.get("/api/members")
def members(search: str = Query(default="", max_length=100)):
    term = f"%{search.strip()}%"
    return fetch_all("""SELECT member_id,member_name,member_no,email,phone,member_type,membership_date
                        FROM members WHERE member_name LIKE %s OR member_no LIKE %s ORDER BY member_id DESC""",
                     (term, term))


@app.post("/api/members", status_code=201)
def add_member(member: MemberCreate):
    _, _ = execute("""INSERT INTO members(member_name,member_no,email,phone,member_type)
                      VALUES(%s,%s,%s,%s,%s)""",
                   (member.member_name.strip(), member.member_no.strip(), member.email or None,
                    member.phone or None, member.member_type))
    return {"message": "Member registered successfully"}


@app.get("/api/issues")
def issues(status: str = "all"):
    if status not in {"all", "Issued", "Returned", "Overdue"}:
        raise HTTPException(status_code=400, detail="Invalid status filter")
    condition = ""
    if status == "Issued":
        condition = "WHERE i.issue_status='Issued'"
    elif status == "Returned":
        condition = "WHERE i.issue_status='Returned'"
    elif status == "Overdue":
        condition = "WHERE i.issue_status='Issued' AND i.due_date < CURRENT_DATE"
    return fetch_all(f"""
      SELECT i.issue_id,b.title,m.member_name,m.member_no,i.issue_date,i.due_date,i.issue_status,
             CASE WHEN i.issue_status='Issued' AND i.due_date<CURRENT_DATE
                  THEN DATEDIFF(CURRENT_DATE,i.due_date)*5 ELSE COALESCE(r.fine_amount,0) END AS fine_amount,
             r.return_date
      FROM book_issues i JOIN books b ON b.book_id=i.book_id
      JOIN members m ON m.member_id=i.member_id
      LEFT JOIN book_returns r ON r.issue_id=i.issue_id
      {condition}
      ORDER BY i.issue_id DESC
    """)


@app.post("/api/issues", status_code=201)
def issue_book(issue: IssueCreate):
    if issue.due_date < date.today():
        raise HTTPException(status_code=400, detail="Due date cannot be in the past.")
    conn = get_connection()
    try:
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT available_copies FROM books WHERE book_id=%s FOR UPDATE", (issue.book_id,))
        book = cur.fetchone()
        if not book:
            raise HTTPException(status_code=404, detail="Book not found")
        if book["available_copies"] < 1:
            raise HTTPException(status_code=409, detail="No copies are currently available.")
        cur.execute("SELECT member_id FROM members WHERE member_id=%s", (issue.member_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Member not found")
        cur.execute("""SELECT issue_id FROM book_issues WHERE book_id=%s AND member_id=%s AND issue_status='Issued'""",
                    (issue.book_id, issue.member_id))
        if cur.fetchone():
            raise HTTPException(status_code=409, detail="This member already has this book issued.")
        cur.execute("""INSERT INTO book_issues(book_id,member_id,librarian_id,issue_date,due_date,issue_status)
                       VALUES(%s,%s,1,CURRENT_DATE,%s,'Issued')""", (issue.book_id, issue.member_id, issue.due_date))
        issue_id = cur.lastrowid
        cur.execute("UPDATE books SET available_copies=available_copies-1 WHERE book_id=%s", (issue.book_id,))
        conn.commit()
        return {"message": "Book issued successfully", "issue_id": issue_id}
    except HTTPException:
        conn.rollback()
        raise
    except Error as exc:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        conn.close()


@app.post("/api/issues/{issue_id}/return")
def return_book(issue_id: int):
    conn = get_connection()
    try:
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)
        cur.execute("""SELECT issue_id,book_id,due_date,issue_status FROM book_issues WHERE issue_id=%s FOR UPDATE""",
                    (issue_id,))
        issue = cur.fetchone()
        if not issue:
            raise HTTPException(status_code=404, detail="Issue record not found")
        if issue["issue_status"] == "Returned":
            raise HTTPException(status_code=409, detail="This book has already been returned.")
        today = date.today()
        fine = max(0, (today - issue["due_date"]).days) * 5
        cur.execute("UPDATE book_issues SET issue_status='Returned' WHERE issue_id=%s", (issue_id,))
        cur.execute("INSERT INTO book_returns(issue_id,return_date,fine_amount) VALUES(%s,%s,%s)",
                    (issue_id, today, fine))
        cur.execute("UPDATE books SET available_copies=available_copies+1 WHERE book_id=%s", (issue["book_id"],))
        conn.commit()
        return {"message": "Book returned successfully", "fine_amount": fine, "overdue_days": max(0, (today - issue["due_date"]).days)}
    except HTTPException:
        conn.rollback()
        raise
    except Error as exc:
        conn.rollback()
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        conn.close()


@app.get("/api/reports/overdue")
def overdue_report():
    return fetch_all("""
      SELECT i.issue_id,b.title,m.member_name,m.member_no,i.due_date,
             DATEDIFF(CURRENT_DATE,i.due_date) AS overdue_days,
             DATEDIFF(CURRENT_DATE,i.due_date)*5 AS estimated_fine
      FROM book_issues i JOIN books b ON b.book_id=i.book_id
      JOIN members m ON m.member_id=i.member_id
      WHERE i.issue_status='Issued' AND i.due_date<CURRENT_DATE
      ORDER BY i.due_date
    """)
