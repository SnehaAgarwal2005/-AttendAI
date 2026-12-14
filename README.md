# AttendAI - AI-Powered Smart Attendance Management System

AttendAI is a role-based academic attendance management
platform that combines facial recognition, liveness
detection and GPS-based location verification.

## Live Demo

**Recruiter Demo (no login required):** https://attendai-docker.onrender.com/demo

- [Student preview](https://attendai-docker.onrender.com/demo/student)
- [Faculty preview](https://attendai-docker.onrender.com/demo/faculty)
- [Admin preview](https://attendai-docker.onrender.com/demo/admin)

**Deployed Application (authorized login):** https://attendai-docker.onrender.com

The recruiter demo uses the same Student, Faculty and Admin dashboard layouts as the logged-in application, with fabricated sample data. It is read-only: visitors are not authenticated and cannot use protected data or management/attendance actions.

> Deployed on Render's free service. The app may take time to wake up after inactivity. It contains synthetic demonstration data; the SQLite database is not persistent across deployments. Recruiters can explore without passwords via the read-only demo links above.

## Features

### Student Portal
- AI-powered attendance marking
- GPS geofencing
- Facial liveness verification
- Subject-wise attendance analytics
- Attendance history and shortage alerts
- Class timetable and announcements

### Faculty Portal
- Course and student management
- Live attendance sessions
- Attendance analytics
- Student directory
- Attendance defaulters list
- CSV report generation
- Class scheduling and announcements

### Admin Portal
- Centralized administrative dashboard
- Student and faculty account management
- Course creation and enrollment
- Biometric enrollment management
- Institution-wide attendance analytics
- Timetable and notification management

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript, Jinja2 |
| Database | SQLite |
| Face Detection | OpenCV YuNet |
| Face Recognition | OpenCV SFace |
| Liveness Detection | MediaPipe |
| Authentication | Flask-Login |
| Location Verification | Browser Geolocation |

## System Architecture

Browser Interface
        |
Flask Application
        |
Authentication and Role-Based Access
        |
Face Recognition + Liveness + GPS Verification
        |
SQLite Database
        |
Attendance Analytics and Reports

## Demonstration Dataset

The development environment includes synthetic academic
data for demonstrating dashboard functionality:

- 201 student accounts
- 21 faculty accounts
- 34 courses
- 1,203 course enrollments
- Over 21,000 subject attendance records

These figures include generated demonstration data
and do not represent actual institutional attendance.

## Installation

Clone the repository and enter the project directory.

Create a virtual environment:

    python -m venv .venv

Activate the environment on Windows:

    .venv\Scripts\activate

Install dependencies:

    pip install -r requirements.txt

Configure the environment variables, required AI models,
database initialization and local demo accounts.

Start the application:

    python -m flask --app app run --port 5002

Open:

    http://127.0.0.1:5002

## Security and Privacy

- Role-based access control
- Password hashing
- Session-based authentication
- Duplicate attendance prevention
- Location-based attendance verification
- Liveness verification

Private biometric data, databases and credentials
must not be committed to the repository.

## Limitations

This is an academic prototype. Production deployment
requires additional biometric privacy safeguards,
security testing, HTTPS and anti-spoofing validation.

## Future Enhancements

- PostgreSQL integration
- Mobile application
- Institutional ERP integration
- Email and push notifications
- Persistent PostgreSQL deployment
- Advanced anti-spoofing techniques

## Developer

Sneha Agarwal
B.Tech Computer Science and Engineering
VIT Bhopal University

