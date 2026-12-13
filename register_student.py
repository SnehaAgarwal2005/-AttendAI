
import cv2
import os
import csv

# Create folders and files
DATASET_DIR = "dataset"
CSV_FILE = "students.csv"

os.makedirs(DATASET_DIR, exist_ok=True)

# Load face detector
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

# Get student details
student_id = input("Enter Student ID: ").strip()
student_name = input("Enter Student Name: ").strip()

if not student_id or not student_name:
    print("Student ID and name cannot be empty.")
    exit()

# Check whether student is already registered
if os.path.exists(CSV_FILE):
    with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:
        students = list(csv.DictReader(file))

    if any(s["student_id"] == student_id for s in students):
        print("This Student ID is already registered.")
        exit()

# Create student image folder
student_folder = os.path.join(DATASET_DIR, student_id)
os.makedirs(student_folder, exist_ok=True)

# Start webcam
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Could not access webcam.")
    exit()

count = 0
max_images = 30

print("Look at the camera. Capturing face images...")
print("Press Q to stop.")

while count < max_images:
    success, frame = camera.read()

    if not success:
        print("Unable to read camera.")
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

        filename = os.path.join(
            student_folder, f"{count + 1}.jpg"
        )

        cv2.imwrite(filename, face)
        count += 1

        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)

        if count >= max_images:
            break

    cv2.putText(
        frame,
        f"Images captured: {count}/{max_images}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2
    )

    cv2.imshow("Student Registration", frame)

    if cv2.waitKey(150) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()

# Save student details only if images were captured
if count > 0:
    file_exists = os.path.exists(CSV_FILE)

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)

        if not file_exists:
            writer.writerow(["student_id", "student_name"])

        writer.writerow([student_id, student_name])

    print(f"Registration successful for {student_name}!")
    print(f"Images captured: {count}")
else:
    print("No face images captured. Registration not saved.")
