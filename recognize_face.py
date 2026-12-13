
import cv2
import json
import csv
import os
from datetime import datetime

MODEL_FILE = "trainer.yml"
LABEL_FILE = "labels.json"
STUDENTS_FILE = "students.csv"

# Load trained model
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read(MODEL_FILE)

# Load student labels
with open(LABEL_FILE, "r") as file:
    labels = json.load(file)

# Load student details
students = {}

with open(STUDENTS_FILE, "r", newline="", encoding="utf-8") as file:
    for student in csv.DictReader(file):
        students[student["student_id"]] = student["student_name"]

# Load face detector
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera not detected!")
    exit()

print("Live face recognition started. Press Q to exit.")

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
        face = gray[y:y+h, x:x+w]
        face = cv2.resize(face, (200, 200))

        label, confidence = recognizer.predict(face)

        student_id = labels.get(str(label))

        # Lower confidence means a closer match in LBPH
        if student_id in students and confidence < 65:
            name = students[student_id]
            display_text = f"{name} - {student_id}"
            color = (0, 255, 0)
        else:
            display_text = "Unknown Person"
            color = (0, 0, 255)

        cv2.rectangle(
            frame, (x, y), (x+w, y+h), color, 2
        )

        cv2.putText(
            frame,
            display_text,
            (x, y-10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )

    cv2.imshow("Face Recognition System", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()

