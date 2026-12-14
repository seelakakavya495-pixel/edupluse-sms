"""
Database setup and helper functions for the Student Management System.
Uses Python's built-in sqlite3 module for beginner-friendly SQLite access.
"""

import os
import sqlite3
from werkzeug.security import generate_password_hash

# Store the SQLite database file inside the backend folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "students.db")


def get_db_connection():
    """Create and return a SQLite database connection with row access by column name."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create database tables if they do not exist and insert starter sample data."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Students table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            phone TEXT,
            date_of_birth TEXT,
            gender TEXT,
            department TEXT NOT NULL,
            semester TEXT DEFAULT '1st Semester',
            gpa REAL DEFAULT 3.5,
            address TEXT,
            status TEXT DEFAULT 'Active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # 2. Courses table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_code TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            department TEXT NOT NULL,
            credits INTEGER NOT NULL,
            instructor TEXT NOT NULL,
            schedule TEXT NOT NULL,
            duration TEXT NOT NULL,
            level TEXT NOT NULL,
            description TEXT NOT NULL
        )
        """
    )

    # 3. Enrollments table (many-to-many between students and courses)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS enrollments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_db_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(student_db_id, course_id),
            FOREIGN KEY (student_db_id) REFERENCES students (id) ON DELETE CASCADE,
            FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE
        )
        """
    )

    # 4. Contact messages table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            subject TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    conn.commit()
    seed_sample_data(conn)
    conn.close()


def seed_sample_data(conn):
    """Populate initial courses, sample students, and enrollments if tables are empty."""
    cursor = conn.cursor()

    # Seed courses if empty
    course_count = cursor.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    if course_count == 0:
        sample_courses = [
            (
                "CS101",
                "Introduction to Computer Science",
                "Computer Science",
                4,
                "Dr. Emily Carter",
                "Mon & Wed, 09:00 AM - 10:30 AM",
                "16 Weeks",
                "Beginner",
                "Core programming fundamentals, problem-solving techniques, algorithms, and Python basics.",
            ),
            (
                "CS204",
                "Web Development & Flask",
                "Computer Science",
                3,
                "Prof. Daniel Brooks",
                "Tue & Thu, 11:00 AM - 12:30 PM",
                "16 Weeks",
                "Intermediate",
                "Build modern responsive websites with HTML5, CSS3, JavaScript, REST APIs, and Python Flask.",
            ),
            (
                "DS301",
                "Database Systems & SQLite",
                "Data Science",
                4,
                "Dr. Sophia Patel",
                "Mon & Wed, 02:00 PM - 03:30 PM",
                "16 Weeks",
                "Intermediate",
                "Relational database design, SQL querying, normalization, indexing, and backend integration.",
            ),
            (
                "DS310",
                "Applied Machine Learning",
                "Data Science",
                4,
                "Dr. Marcus Chen",
                "Fri, 10:00 AM - 01:00 PM",
                "16 Weeks",
                "Advanced",
                "Supervised and unsupervised learning, model evaluation, feature engineering, and ethical AI.",
            ),
            (
                "BUS102",
                "Principles of Management",
                "Business Administration",
                3,
                "Prof. Olivia Bennett",
                "Tue & Thu, 09:30 AM - 11:00 AM",
                "14 Weeks",
                "Beginner",
                "Organizational leadership, strategic planning, team dynamics, and modern business operations.",
            ),
            (
                "ENG201",
                "Digital Electronics & Embedded Systems",
                "Electrical Engineering",
                4,
                "Dr. Liam O'Connor",
                "Mon & Wed, 01:00 PM - 02:30 PM",
                "16 Weeks",
                "Intermediate",
                "Logic gates, microcontrollers, circuit simulation, and hardware-software interfacing.",
            ),
            (
                "MATH110",
                "Linear Algebra & Discrete Math",
                "Mathematics",
                3,
                "Prof. Hannah Kim",
                "Tue & Thu, 02:00 PM - 03:30 PM",
                "16 Weeks",
                "Beginner",
                "Vectors, matrices, graph theory, combinatorics, and mathematical foundations for computing.",
            ),
            (
                "DES105",
                "UI/UX Design Fundamentals",
                "Design & Media",
                3,
                "Prof. Noah Rivera",
                "Thu, 03:30 PM - 06:00 PM",
                "12 Weeks",
                "Beginner",
                "User research, wireframing, typography, color systems, accessibility, and responsive layouts.",
            ),
        ]
        cursor.executemany(
            """
            INSERT INTO courses (
                course_code, title, department, credits, instructor,
                schedule, duration, level, description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_courses,
        )

    # Seed sample students if empty
    student_count = cursor.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    if student_count == 0:
        demo_password = generate_password_hash("Student@123")
        sample_students = [
            (
                "STU-2026-001",
                "Alex Johnson",
                "alex.johnson@edupulse.edu",
                demo_password,
                "+1 (555) 234-5678",
                "2004-05-14",
                "Male",
                "Computer Science",
                "4th Semester",
                3.85,
                "742 Evergreen Ave, Boston, MA",
                "Active",
            ),
            (
                "STU-2026-002",
                "Maya Lin",
                "maya.lin@edupulse.edu",
                demo_password,
                "+1 (555) 345-6789",
                "2005-02-22",
                "Female",
                "Data Science",
                "3rd Semester",
                3.92,
                "118 Maple Street, Cambridge, MA",
                "Active",
            ),
            (
                "STU-2026-003",
                "David Morales",
                "david.morales@edupulse.edu",
                demo_password,
                "+1 (555) 456-7890",
                "2003-11-09",
                "Male",
                "Business Administration",
                "5th Semester",
                3.60,
                "890 Oak Boulevard, Somerville, MA",
                "Active",
            ),
            (
                "STU-2026-004",
                "Priya Sharma",
                "priya.sharma@edupulse.edu",
                demo_password,
                "+1 (555) 567-8901",
                "2004-08-30",
                "Female",
                "Electrical Engineering",
                "4th Semester",
                3.78,
                "45 Beacon Hill Rd, Boston, MA",
                "Active",
            ),
            (
                "STU-2026-005",
                "Ethan Wright",
                "ethan.wright@edupulse.edu",
                demo_password,
                "+1 (555) 678-9012",
                "2005-07-17",
                "Male",
                "Design & Media",
                "2nd Semester",
                3.45,
                "210 Harbor View, Quincy, MA",
                "Active",
            ),
        ]
        cursor.executemany(
            """
            INSERT INTO students (
                student_id, full_name, email, password_hash, phone,
                date_of_birth, gender, department, semester, gpa, address, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_students,
        )

        # Enroll sample students into initial courses
        sample_enrollments = [
            (1, 1),
            (1, 2),
            (1, 3),
            (2, 3),
            (2, 4),
            (3, 5),
            (4, 6),
            (4, 7),
            (5, 8),
        ]
        cursor.executemany(
            "INSERT OR IGNORE INTO enrollments (student_db_id, course_id) VALUES (?, ?)",
            sample_enrollments,
        )

    conn.commit()
