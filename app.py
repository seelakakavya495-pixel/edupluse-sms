"""
Flask Backend for the Student Management System.
Serves the frontend pages and provides REST API endpoints backed by SQLite.
"""

import os
import re
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db_connection, init_db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend"))

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "edupulse-dev-secret-key-change-in-prod")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Ensure tables and initial sample data exist on startup
init_db()
@app.route("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")

# ---------------------------------------------------------------------------
# CORS support (helpful if frontend is opened separately via Live Server)
# ---------------------------------------------------------------------------
@app.after_request
def add_cors_headers(response):
    origin = request.headers.get("Origin")
    if origin:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return response


@app.route("/api/<path:subpath>", methods=["OPTIONS"])
def handle_api_options(subpath):
    return ("", 204)


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------
def format_student_row(row):
    """Convert a SQLite student Row into a safe dictionary (without password_hash)."""
    return {
        "id": row["id"],
        "student_id": row["student_id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "phone": row["phone"] or "",
        "date_of_birth": row["date_of_birth"] or "",
        "gender": row["gender"] or "",
        "department": row["department"],
        "semester": row["semester"] or "1st Semester",
        "gpa": row["gpa"] if row["gpa"] is not None else 0.0,
        "address": row["address"] or "",
        "status": row["status"] or "Active",
        "created_at": row["created_at"],
    }


def generate_next_student_id(conn):
    """Generate a readable, unique Student ID such as STU-2026-006."""
    year = datetime.now().year
    last_row = conn.execute("SELECT MAX(id) AS max_id FROM students").fetchone()
    next_number = (last_row["max_id"] or 0) + 1
    candidate = f"STU-{year}-{next_number:03d}"

    # Ensure uniqueness even if rows were deleted earlier
    while conn.execute("SELECT 1 FROM students WHERE student_id = ?", (candidate,)).fetchone():
        next_number += 1
        candidate = f"STU-{year}-{next_number:03d}"
    return candidate


def is_valid_email(email):
    """Basic email format validation."""
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email or ""))


# ---------------------------------------------------------------------------
# Frontend Page Routes
# ---------------------------------------------------------------------------
@app.route("/")
def serve_home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def serve_frontend_files(filename):
    """Serve HTML, CSS, JS, and asset files from the frontend folder."""
    file_path = os.path.join(FRONTEND_DIR, filename)
    if os.path.isfile(file_path):
        return send_from_directory(FRONTEND_DIR, filename)
    return jsonify({"error": "Page or file not found"}), 404


# ---------------------------------------------------------------------------
# Public Stats & Health Endpoints
# ---------------------------------------------------------------------------
@app.route("/api/stats", methods=["GET"])
def get_stats():
    conn = get_db_connection()
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_courses = conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0]
    total_enrollments = conn.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0]
    total_departments = conn.execute(
        "SELECT COUNT(DISTINCT department) FROM courses"
    ).fetchone()[0]
    conn.close()

    return jsonify(
        {
            "total_students": total_students,
            "total_courses": total_courses,
            "total_enrollments": total_enrollments,
            "total_departments": total_departments,
        }
    )


# ---------------------------------------------------------------------------
# Authentication Endpoints (Register, Login, Logout, Current User)
# ---------------------------------------------------------------------------
@app.route("/api/register", methods=["POST"])
def register_student():
    data = request.get_json(silent=True) or {}

    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    phone = (data.get("phone") or "").strip()
    date_of_birth = (data.get("date_of_birth") or "").strip()
    gender = (data.get("gender") or "").strip()
    department = (data.get("department") or "").strip()
    semester = (data.get("semester") or "1st Semester").strip()
    address = (data.get("address") or "").strip()
    course_id = data.get("course_id")

    if not full_name or not email or not password or not department:
        return (
            jsonify(
                {
                    "error": "Full name, email, password, and department are required."
                }
            ),
            400,
        )

    if not is_valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    if len(password) < 6:
        return (
            jsonify({"error": "Password must be at least 6 characters long."}),
            400,
        )

    conn = get_db_connection()
    existing = conn.execute(
        "SELECT id FROM students WHERE email = ?", (email,)
    ).fetchone()
    if existing:
        conn.close()
        return (
            jsonify({"error": "An account with this email already exists."}),
            409,
        )

    student_id = generate_next_student_id(conn)
    password_hash = generate_password_hash(password)

    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO students (
            student_id, full_name, email, password_hash, phone,
            date_of_birth, gender, department, semester, gpa, address, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            student_id,
            full_name,
            email,
            password_hash,
            phone,
            date_of_birth,
            gender,
            department,
            semester,
            3.5,
            address,
            "Active",
        ),
    )
    new_db_id = cursor.lastrowid

    # Optional initial course enrollment chosen during registration
    if course_id:
        course_exists = conn.execute(
            "SELECT id FROM courses WHERE id = ?", (course_id,)
        ).fetchone()
        if course_exists:
            cursor.execute(
                "INSERT OR IGNORE INTO enrollments (student_db_id, course_id) VALUES (?, ?)",
                (new_db_id, course_id),
            )

    conn.commit()
    new_student = conn.execute(
        "SELECT * FROM students WHERE id = ?", (new_db_id,)
    ).fetchone()
    conn.close()

    # Automatically sign in the newly registered student
    session["student_db_id"] = new_db_id

    return (
        jsonify(
            {
                "message": "Registration successful!",
                "student": format_student_row(new_student),
            }
        ),
        201,
    )


@app.route("/api/login", methods=["POST"])
def login_student():
    data = request.get_json(silent=True) or {}
    identifier = (data.get("identifier") or data.get("email") or "").strip()
    password = data.get("password") or ""

    if not identifier or not password:
        return (
            jsonify({"error": "Email (or Student ID) and password are required."}),
            400,
        )

    conn = get_db_connection()
    student = conn.execute(
        """
        SELECT * FROM students
        WHERE LOWER(email) = LOWER(?) OR UPPER(student_id) = UPPER(?)
        """,
        (identifier, identifier),
    ).fetchone()
    conn.close()

    if not student or not check_password_hash(student["password_hash"], password):
        return jsonify({"error": "Invalid email/Student ID or password."}), 401

    session["student_db_id"] = student["id"]

    return jsonify(
        {
            "message": "Login successful!",
            "student": format_student_row(student),
        }
    )


@app.route("/api/logout", methods=["POST"])
def logout_student():
    session.pop("student_db_id", None)
    return jsonify({"message": "Logged out successfully."})


@app.route("/api/me", methods=["GET", "PUT"])
def current_student():
    student_db_id = session.get("student_db_id")
    if not student_db_id:
        return jsonify({"error": "Not authenticated."}), 401

    conn = get_db_connection()
    student = conn.execute(
        "SELECT * FROM students WHERE id = ?", (student_db_id,)
    ).fetchone()

    if not student:
        session.pop("student_db_id", None)
        conn.close()
        return jsonify({"error": "Student account not found."}), 404

    if request.method == "PUT":
        data = request.get_json(silent=True) or {}
        full_name = (data.get("full_name") or student["full_name"]).strip()
        phone = (data.get("phone") if data.get("phone") is not None else student["phone"] or "").strip()
        department = (data.get("department") or student["department"]).strip()
        semester = (data.get("semester") or student["semester"]).strip()
        address = (data.get("address") if data.get("address") is not None else student["address"] or "").strip()
        date_of_birth = (data.get("date_of_birth") if data.get("date_of_birth") is not None else student["date_of_birth"] or "").strip()
        gender = (data.get("gender") if data.get("gender") is not None else student["gender"] or "").strip()

        if not full_name or not department:
            conn.close()
            return jsonify({"error": "Full name and department cannot be empty."}), 400

        conn.execute(
            """
            UPDATE students
            SET full_name = ?, phone = ?, department = ?, semester = ?,
                address = ?, date_of_birth = ?, gender = ?
            WHERE id = ?
            """,
            (
                full_name,
                phone,
                department,
                semester,
                address,
                date_of_birth,
                gender,
                student_db_id,
            ),
        )
        conn.commit()
        student = conn.execute(
            "SELECT * FROM students WHERE id = ?", (student_db_id,)
        ).fetchone()

    enrolled_courses = conn.execute(
        """
        SELECT c.*, e.enrolled_at
        FROM courses c
        INNER JOIN enrollments e ON e.course_id = c.id
        WHERE e.student_db_id = ?
        ORDER BY c.course_code ASC
        """,
        (student_db_id,),
    ).fetchall()

    conn.close()

    return jsonify(
        {
            "student": format_student_row(student),
            "enrolled_courses": [dict(row) for row in enrolled_courses],
        }
    )


# ---------------------------------------------------------------------------
# Student Directory Endpoints (Display, Search, Update, Delete Student Details)
# ---------------------------------------------------------------------------
@app.route("/api/students", methods=["GET"])
def list_students():
    search = (request.args.get("search") or "").strip()
    department = (request.args.get("department") or "").strip()

    query = """
        SELECT s.*, COUNT(e.id) AS course_count
        FROM students s
        LEFT JOIN enrollments e ON e.student_db_id = s.id
        WHERE 1=1
    """
    params = []

    if search:
        query += """
            AND (
                LOWER(s.full_name) LIKE LOWER(?)
                OR LOWER(s.email) LIKE LOWER(?)
                OR LOWER(s.student_id) LIKE LOWER(?)
            )
        """
        like_term = f"%{search}%"
        params.extend([like_term, like_term, like_term])

    if department and department != "All":
        query += " AND s.department = ?"
        params.append(department)

    query += " GROUP BY s.id ORDER BY s.id DESC"

    conn = get_db_connection()
    rows = conn.execute(query, params).fetchall()
    conn.close()

    students = []
    for row in rows:
        item = format_student_row(row)
        item["course_count"] = row["course_count"]
        students.append(item)

    return jsonify({"students": students})


@app.route("/api/students/<int:student_db_id>", methods=["GET", "PUT", "DELETE"])
def manage_student_detail(student_db_id):
    conn = get_db_connection()
    student = conn.execute(
        "SELECT * FROM students WHERE id = ?", (student_db_id,)
    ).fetchone()

    if not student:
        conn.close()
        return jsonify({"error": "Student not found."}), 404

    if request.method == "GET":
        courses = conn.execute(
            """
            SELECT c.id, c.course_code, c.title, c.credits, c.instructor
            FROM courses c
            INNER JOIN enrollments e ON e.course_id = c.id
            WHERE e.student_db_id = ?
            ORDER BY c.course_code ASC
            """,
            (student_db_id,),
        ).fetchall()
        conn.close()
        result = format_student_row(student)
        result["courses"] = [dict(c) for c in courses]
        return jsonify({"student": result})

    if request.method == "PUT":
        data = request.get_json(silent=True) or {}
        full_name = (data.get("full_name") or student["full_name"]).strip()
        department = (data.get("department") or student["department"]).strip()
        semester = (data.get("semester") or student["semester"]).strip()
        phone = (data.get("phone") if data.get("phone") is not None else student["phone"] or "").strip()
        status = (data.get("status") or student["status"] or "Active").strip()
        address = (data.get("address") if data.get("address") is not None else student["address"] or "").strip()

        gpa = student["gpa"]
        if data.get("gpa") is not None and data.get("gpa") != "":
            try:
                gpa = float(data.get("gpa"))
                if gpa < 0.0 or gpa > 4.0:
                    conn.close()
                    return jsonify({"error": "GPA must be between 0.0 and 4.0."}), 400
            except ValueError:
                conn.close()
                return jsonify({"error": "GPA must be a valid number."}), 400

        if not full_name or not department:
            conn.close()
            return jsonify({"error": "Full name and department are required."}), 400

        conn.execute(
            """
            UPDATE students
            SET full_name = ?, department = ?, semester = ?,
                phone = ?, status = ?, gpa = ?, address = ?
            WHERE id = ?
            """,
            (full_name, department, semester, phone, status, gpa, address, student_db_id),
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM students WHERE id = ?", (student_db_id,)
        ).fetchone()
        conn.close()
        return jsonify(
            {
                "message": "Student record updated successfully.",
                "student": format_student_row(updated),
            }
        )

    # DELETE request
    conn.execute("DELETE FROM students WHERE id = ?", (student_db_id,))
    conn.commit()
    conn.close()

    if session.get("student_db_id") == student_db_id:
        session.pop("student_db_id", None)

    return jsonify({"message": "Student record deleted successfully."})


# ---------------------------------------------------------------------------
# Course Information & Enrollment Endpoints
# ---------------------------------------------------------------------------
@app.route("/api/courses", methods=["GET"])
def list_courses():
    search = (request.args.get("search") or "").strip()
    department = (request.args.get("department") or "").strip()
    student_db_id = session.get("student_db_id")

    query = "SELECT * FROM courses WHERE 1=1"
    params = []

    if search:
        query += """
            AND (
                LOWER(title) LIKE LOWER(?)
                OR LOWER(course_code) LIKE LOWER(?)
                OR LOWER(instructor) LIKE LOWER(?)
            )
        """
        like_term = f"%{search}%"
        params.extend([like_term, like_term, like_term])

    if department and department != "All":
        query += " AND department = ?"
        params.append(department)

    query += " ORDER BY course_code ASC"

    conn = get_db_connection()
    rows = conn.execute(query, params).fetchall()

    enrolled_ids = set()
    if student_db_id:
        enrolled_rows = conn.execute(
            "SELECT course_id FROM enrollments WHERE student_db_id = ?",
            (student_db_id,),
        ).fetchall()
        enrolled_ids = {r["course_id"] for r in enrolled_rows}

    conn.close()

    courses = []
    for row in rows:
        item = dict(row)
        item["is_enrolled"] = row["id"] in enrolled_ids
        courses.append(item)

    return jsonify({"courses": courses})


@app.route("/api/enroll", methods=["POST"])
def enroll_in_course():
    student_db_id = session.get("student_db_id")
    if not student_db_id:
        return jsonify({"error": "Please log in first to enroll in a course."}), 401

    data = request.get_json(silent=True) or {}
    course_id = data.get("course_id")

    if not course_id:
        return jsonify({"error": "Course ID is required."}), 400

    conn = get_db_connection()
    course = conn.execute(
        "SELECT id, title FROM courses WHERE id = ?", (course_id,)
    ).fetchone()
    if not course:
        conn.close()
        return jsonify({"error": "Selected course does not exist."}), 404

    existing = conn.execute(
        "SELECT id FROM enrollments WHERE student_db_id = ? AND course_id = ?",
        (student_db_id, course_id),
    ).fetchone()
    if existing:
        conn.close()
        return jsonify({"error": "You are already enrolled in this course."}), 409

    conn.execute(
        "INSERT INTO enrollments (student_db_id, course_id) VALUES (?, ?)",
        (student_db_id, course_id),
    )
    conn.commit()
    conn.close()

    return jsonify({"message": f"Successfully enrolled in {course['title']}!"}), 201


@app.route("/api/enroll/<int:course_id>", methods=["DELETE"])
def drop_course(course_id):
    student_db_id = session.get("student_db_id")
    if not student_db_id:
        return jsonify({"error": "Please log in first."}), 401

    conn = get_db_connection()
    conn.execute(
        "DELETE FROM enrollments WHERE student_db_id = ? AND course_id = ?",
        (student_db_id, course_id),
    )
    conn.commit()
    conn.close()

    return jsonify({"message": "Course dropped successfully."})


# ---------------------------------------------------------------------------
# Contact Form Endpoint
# ---------------------------------------------------------------------------
@app.route("/api/contact", methods=["POST"])
def submit_contact_message():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    subject = (data.get("subject") or "").strip()
    message = (data.get("message") or "").strip()

    if not name or not email or not subject or not message:
        return jsonify({"error": "All contact fields are required."}), 400

    if not is_valid_email(email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO contact_messages (name, email, subject, message)
        VALUES (?, ?, ?, ?)
        """,
        (name, email, subject, message),
    )
    conn.commit()
    conn.close()

    return (
        jsonify(
            {
                "message": "Thank you for reaching out! Your message has been received."
            }
        ),
        201,
    )


if __name__ == "__main__":
    print("Starting EduPulse Student Management System...")
    print("Open your browser at: http://127.0.0.1:5000")
    app.run(debug=True, host="127.0.0.1", port=5000)
