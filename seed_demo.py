"""Local synthetic data only. Run once; reruns do not duplicate records."""
import random,secrets
from datetime import datetime,timedelta
from werkzeug.security import generate_password_hash
import db
from courses import init_courses
from enrollment import init_enrollment
def init_academic():

    with db.connect() as con:

        con.executescript("""
            CREATE TABLE IF NOT EXISTS class_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                status TEXT DEFAULT 'open',
                FOREIGN KEY(course_id) REFERENCES courses(id)
            );

            CREATE UNIQUE INDEX IF NOT EXISTS one_open_session
            ON class_sessions(course_id)
            WHERE status='open';

            CREATE TABLE IF NOT EXISTS subject_attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                student_id INTEGER NOT NULL,
                marked_at TEXT NOT NULL,
                distance_m REAL NOT NULL,
                UNIQUE(session_id, student_id),
                FOREIGN KEY(session_id) REFERENCES class_sessions(id),
                FOREIGN KEY(student_id) REFERENCES accounts(id)
            );
        """)


rng=random.Random(42)
db.init_db();db.init_accounts();init_courses();init_enrollment();init_academic()
subjects=['Data Structures','Database Systems','Operating Systems','Computer Networks','Software Engineering','Algorithms','Machine Learning','Deep Learning','Computer Vision','Natural Language Processing','AI Ethics','Data Mining','Network Security','Cryptography','Digital Forensics','Secure Coding','Cloud Security','Web Security','Learning Analytics','Instructional Design','AR and VR','Educational Psychology','Digital Learning','Human Computer Interaction','Engineering Mathematics','Statistics','Physics','Discrete Mathematics','Linear Algebra','Probability']
with db.connect() as c:
 if c.execute("SELECT 1 FROM accounts WHERE email LIKE '%@demo.invalid' LIMIT 1").fetchone(): raise SystemExit('Demo accounts already exist; no changes made.')
 def account(name,email,role):
  return c.execute('INSERT INTO accounts(name,email,password_hash,role) VALUES(?,?,?,?)',(name,email,generate_password_hash(secrets.token_urlsafe(32)),role)).lastrowid
 faculty=[account(f'Demo Faculty {i:02}',f'faculty{i:02}@demo.invalid','faculty') for i in range(1,21)]
 students=[account(f'Demo Student {i:03}',f'student{i:03}@demo.invalid','student') for i in range(1,201)]
 course_ids=[c.execute('INSERT INTO courses(code,name,semester,section,faculty_id) VALUES(?,?,?,?,?)',(f'DEMO{i+1:03}',name,5,'A',faculty[i%20])).lastrowid for i,name in enumerate(subjects)]
 now=datetime.now().replace(hour=9,minute=0,second=0,microsecond=0)
 enrolled=(now-timedelta(days=45)).isoformat()
 for student in students:
  for course in rng.sample(course_ids,6): c.execute('INSERT INTO enrollments(student_id,course_id,enrolled_at) VALUES(?,?,?)',(student,course,enrolled))
 for course in course_ids:
  roster=[r[0] for r in c.execute('SELECT student_id FROM enrollments WHERE course_id=?',(course,))]
  for day in range(20,0,-1):
   start=now-timedelta(days=day); end=start+timedelta(hours=1)
   sid=c.execute("INSERT INTO class_sessions(course_id,started_at,ended_at,status) VALUES(?,?,?,'closed')",(course,start.isoformat(),end.isoformat())).lastrowid
   for student in roster:
    if rng.random()<(.65 if student%7==0 else .92): c.execute('INSERT INTO subject_attendance(session_id,student_id,marked_at,distance_m) VALUES(?,?,?,?)',(sid,student,(start+timedelta(minutes=5)).isoformat(),0))
print('Added 200 synthetic students, 20 faculty, 30 courses, 1200 enrollments and 600 completed sessions. Demo accounts have random undisclosed passwords and no biometrics.')
