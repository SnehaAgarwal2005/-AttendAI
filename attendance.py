
import cv2
import json
import csv
import os
from datetime import datetime

MODEL_FILE = "trainer.yml"
LABEL_FILE = "labels.json"
STUDENTS_FILE = "students.csv"
ATTENDANCE_FILE = "attendance.csv"

# Load trained model
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read(MODEL_FILE)

# Load label mapping
with open(LABEL_FILE, "r") as file:
    labels = json.load(file)

# Load student information
students = {}

with open(STUDENTS_FILE, "r", newline="", encoding="utf-8") as file:
    for student in csv.DictReader(file):
        students[student["student_id"]] = student["student_name"]

# Load face detector
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

# Track students already marked today
marked_today = set()
today = datetime.now().strftime("%Y-%m-%d")

if os.path.exists(ATTENDANCE_FILE):
    with open(ATTENDANCE_FILE, "r", newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["date"] == today:
                marked_today.add(row["student_id"])

# Create attendance file if needed
file_exists = os.path.exists(ATTENDANCE_FILE)

if not file_exists:
    with open(ATTENDANCE_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["student_id", "name", "date", "time", "status"])

# Start webcam
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera not detected!")
    exit()

print("Attendance system started. Press Q to exit.")

while True:
    success, frame = camera.read()

    if not success:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(100, 100)
    )

    for (x, y, w, h) in faces:
        face = cv2.resize(gray[y:y+h, x:x+w], (200, 200))

        label, confidence = recognizer.predict(face)
        student_id = labels.get(str(label))

        if student_id in students and confidence < 65:
            name = students[student_id]
            color = (0, 255, 0)

            if student_id not in marked_today:
                now = datetime.now()
                date = now.strftime("%Y-%m-%d")
                time = now.strftime("%H:%M:%S")

                with open(ATTENDANCE_FILE, "a", newline="", encoding="utf-8") as file:
                    writer = csv.writer(file)
                    writer.writerow([
                        student_id, name, date, time, "Present"
                    ])

                marked_today.add(student_id)

                print(f"Attendance marked: {name} ({student_id})")

            display_text = f"{name} - Present"

        else:
            color = (0, 0, 255)
            display_text = "Unknown Person"

        cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)

        cv2.putText(
            frame,
            display_text,
            (x, y-10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )

    cv2.imshow("Automatic Attendance System", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()

print("Attendance session ended.")
