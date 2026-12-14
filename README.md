# AttendAI - AI-Powered Smart Attendance Management System

AttendAI is a role-based academic attendance management
platform that combines facial recognition, liveness
detection and GPS-based location verification.

## Live Application & Recruiter Login

**Open the real AttendAI app:** https://attendai-docker.onrender.com

Use the following **public demonstration credentials** to explore the actual role-based dashboards (not the read-only dashboard preview).

| Portal | Login email | Demo password |
| --- | --- | --- |
| Student | `student@attendai.com` | `qwerty@12345` |
| Faculty | `faculty@attendai.com` | `qwerty@12345` |
| Admin | `admin@attendai.com` | `qwerty@12345` |

**Important:** These credentials must also be configured in Render's private `STUDENT_PASSWORD`, `FACULTY_PASSWORD`, and `ADMIN_PASSWORD` environment variables. Listing them here does not set or verify the deployed passwords. The published credentials are intended **only for a disposable synthetic demonstration environment**. Since the actual Admin and Faculty roles allow modifying records, do **not** store real identities, biometric profiles, or institutional data in this public demo deployment. Use separate secure credentials for any real deployment.

### Camera-based attendance demonstration

AttendAI's main feature is **live camera face recognition with liveness and GPS checks**, not just attendance analytics.

1. Log in through the **Faculty Portal** to review courses and open a class attendance session.
2. Use authorized Faculty/Admin face registration to enroll the test person's face, and link that face to the Student account before marking attendance.
3. Log in through the **Student Portal**, open **Mark Attendance**, allow browser camera and location permissions, follow the liveness challenge, and submit attendance for an active enrolled class.
4. The app checks the captured face, face-to-account match, liveness challenge, GPS geofence, and duplicate attendance.

**Camera limitation:** The deployed synthetic student account is not automatically linked to a registered face. Camera attendance requires a real consented test face to be registered and linked, valid location permissions within the configured geofence, and an active class session. Login alone does not complete this workflow.

> Hosting: Render's free service may sleep after inactivity and uses an ephemeral SQLite database. Sample records may be regenerated when the container starts. Don't use this deployment to retain real biometric or attendance records.

[Optional read-only dashboard preview](https://attendai-docker.onrender.com/demo) (visualizations only, **not** the face-camera workflow).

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

Never commit private secrets, real biometric data, or production account credentials. The credentials shown above are intentionally published for this synthetic demo only.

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

