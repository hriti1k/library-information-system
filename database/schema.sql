-- Local demo reset script: drops existing library_db tables. Do not run on real data.
CREATE DATABASE IF NOT EXISTS library_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE library_db;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS book_returns;
DROP TABLE IF EXISTS book_issues;
DROP TABLE IF EXISTS book_authors;
DROP TABLE IF EXISTS books;
DROP TABLE IF EXISTS authors;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS publishers;
DROP TABLE IF EXISTS members;
DROP TABLE IF EXISTS librarians;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE publishers (
  publisher_id INT AUTO_INCREMENT PRIMARY KEY,
  publisher_name VARCHAR(150) NOT NULL UNIQUE,
  city VARCHAR(100)
);

CREATE TABLE categories (
  category_id INT AUTO_INCREMENT PRIMARY KEY,
  category_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE authors (
  author_id INT AUTO_INCREMENT PRIMARY KEY,
  author_name VARCHAR(150) NOT NULL
);

CREATE TABLE books (
  book_id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200) NOT NULL,
  isbn VARCHAR(20) UNIQUE,
  publisher_id INT NULL,
  category_id INT NULL,
  publication_year YEAR NULL,
  total_copies INT NOT NULL DEFAULT 1,
  available_copies INT NOT NULL DEFAULT 1,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_books_publisher FOREIGN KEY (publisher_id) REFERENCES publishers(publisher_id) ON DELETE SET NULL,
  CONSTRAINT fk_books_category FOREIGN KEY (category_id) REFERENCES categories(category_id) ON DELETE SET NULL,
  CONSTRAINT chk_book_copies CHECK (total_copies >= 0 AND available_copies >= 0 AND available_copies <= total_copies)
);

CREATE TABLE book_authors (
  book_id INT NOT NULL,
  author_id INT NOT NULL,
  PRIMARY KEY (book_id, author_id),
  FOREIGN KEY (book_id) REFERENCES books(book_id) ON DELETE CASCADE,
  FOREIGN KEY (author_id) REFERENCES authors(author_id) ON DELETE CASCADE
);

CREATE TABLE members (
  member_id INT AUTO_INCREMENT PRIMARY KEY,
  member_name VARCHAR(150) NOT NULL,
  member_no VARCHAR(50) NOT NULL UNIQUE,
  email VARCHAR(150) NULL,
  phone VARCHAR(25) NULL,
  member_type ENUM('Student','Faculty','Staff') NOT NULL DEFAULT 'Student',
  membership_date DATE NOT NULL DEFAULT (CURRENT_DATE)
);

CREATE TABLE librarians (
  librarian_id INT AUTO_INCREMENT PRIMARY KEY,
  librarian_name VARCHAR(150) NOT NULL,
  email VARCHAR(150) UNIQUE
);

CREATE TABLE book_issues (
  issue_id INT AUTO_INCREMENT PRIMARY KEY,
  book_id INT NOT NULL,
  member_id INT NOT NULL,
  librarian_id INT NULL,
  issue_date DATE NOT NULL DEFAULT (CURRENT_DATE),
  due_date DATE NOT NULL,
  issue_status ENUM('Issued','Returned') NOT NULL DEFAULT 'Issued',
  FOREIGN KEY (book_id) REFERENCES books(book_id),
  FOREIGN KEY (member_id) REFERENCES members(member_id),
  FOREIGN KEY (librarian_id) REFERENCES librarians(librarian_id) ON DELETE SET NULL,
  INDEX idx_issue_status_due (issue_status, due_date)
);

CREATE TABLE book_returns (
  return_id INT AUTO_INCREMENT PRIMARY KEY,
  issue_id INT NOT NULL UNIQUE,
  return_date DATE NOT NULL DEFAULT (CURRENT_DATE),
  fine_amount DECIMAL(10,2) NOT NULL DEFAULT 0,
  FOREIGN KEY (issue_id) REFERENCES book_issues(issue_id) ON DELETE CASCADE
);

INSERT INTO publishers (publisher_name, city) VALUES
('McGraw Hill','New Delhi'),
('Pearson','Noida'),
('MIT Press','Cambridge');

INSERT INTO categories (category_name) VALUES
('Computer Science'),('Mathematics'),('Operating Systems'),('Algorithms');

INSERT INTO authors (author_name) VALUES
('Abraham Silberschatz'),('Thomas H. Cormen'),('Kenneth Rosen'),('Andrew S. Tanenbaum');

INSERT INTO books (title,isbn,publisher_id,category_id,publication_year,total_copies,available_copies) VALUES
('Database System Concepts','9780073523323',1,1,2019,5,4),
('Operating System Concepts','9781119800361',1,3,2021,4,4),
('Introduction to Algorithms','9780262046305',3,4,2022,3,2),
('Engineering Mathematics','9789353941234',2,2,2020,6,6);

INSERT INTO book_authors (book_id,author_id) VALUES (1,1),(2,1),(3,2),(4,3);

INSERT INTO members (member_name,member_no,email,phone,member_type) VALUES
('Aditi Sharma','CSE2026-01','aditi@example.com',NULL,'Student'),
('Rahul Verma','CSE2026-02','rahul@example.com',NULL,'Student'),
('Neha Singh','FAC-014','neha@example.com',NULL,'Faculty');

INSERT INTO librarians (librarian_name,email) VALUES ('Demo Librarian','librarian@example.com');

-- One active loan and one completed loan for realistic demo reports.
INSERT INTO book_issues (book_id,member_id,librarian_id,issue_date,due_date,issue_status) VALUES
(1,1,1,CURRENT_DATE - INTERVAL 10 DAY,CURRENT_DATE - INTERVAL 3 DAY,'Issued'),
(3,2,1,CURRENT_DATE - INTERVAL 20 DAY,CURRENT_DATE - INTERVAL 6 DAY,'Returned');

UPDATE books SET available_copies = available_copies - 1 WHERE book_id = 1;
INSERT INTO book_returns (issue_id,return_date,fine_amount)
VALUES (2,CURRENT_DATE - INTERVAL 4 DAY,10.00);
