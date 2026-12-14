# EduPulse - Student Management System

A clean, modern, and responsive Student Management Website built with **HTML, CSS, JavaScript** for the frontend, **Python Flask** for the backend, and **SQLite** for the database.

## Project Structure

```text
student_management_system/
├── README.md
├── backend/
│   ├── app.py              # Flask server, REST API endpoints, serves frontend pages
│   ├── database.py         # SQLite schema initialization & sample seed data
│   └── requirements.txt    # Python dependencies (Flask)
└── frontend/
    ├── index.html          # 1. Home Page
    ├── register.html       # 2. Student Registration Form
    ├── login.html          # 3. Student Login Page
    ├── dashboard.html      # 4. Student Dashboard
    ├── students.html       # 5. Display Student Details (view, search, edit, delete)
    ├── courses.html        # 6. Course Information & enrollment
    ├── contact.html        # 7. Contact Page
    ├── css/
    │   └── style.css       # Blue & white responsive UI stylesheet
    └── js/
        ├── main.js         # Shared API client, navbar toggle, auth-aware UI
        ├── auth.js         # Registration & login form handlers
        ├── dashboard.js    # Dashboard profile, GPA, & course management
        ├── students.js     # Student directory CRUD & search/filter
        ├── courses.js      # Course catalog & enrollment actions
        └── contact.js      # Contact form submission
```

## How to Run Locally

1. Open a terminal in the `backend` folder:
   ```bash
   cd backend
   ```
2. Install Flask (ideally inside a virtual environment):
   ```bash
   pip install -r requirements.txt
   ```
3. Start the Flask server:
   ```bash
   python app.py
   ```
4. Open your browser and visit:
   ```text
   http://127.0.0.1:5000
   ```

The SQLite database (`backend/students.db`) is created automatically on first run with sample courses and starter student records.

## Demo Student Account

- **Email:** `alex.johnson@edupulse.edu` (or Student ID `STU-2026-001`)
- **Password:** `Student@123`
