
import cv2
import os
import json
import numpy as np

DATASET_DIR = "dataset"
MODEL_FILE = "trainer.yml"
LABEL_FILE = "labels.json"

faces = []
labels = []
label_map = {}

label_number = 0

for student_id in os.listdir(DATASET_DIR):
    student_folder = os.path.join(DATASET_DIR, student_id)

    if not os.path.isdir(student_folder):
        continue

    label_map[label_number] = student_id

    for image_name in os.listdir(student_folder):
        image_path = os.path.join(student_folder, image_name)

        image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)

        if image is None:
            continue

        image = cv2.resize(image, (200, 200))

        faces.append(image)
        labels.append(label_number)

    label_number += 1

if not faces:
    print("No training images found!")
    exit()

# Create and train LBPH recognizer
recognizer = cv2.face.LBPHFaceRecognizer_create()

recognizer.train(
    faces,
    np.array(labels, dtype=np.int32)
)

# Save trained model
recognizer.save(MODEL_FILE)

# Save student label mapping
with open(LABEL_FILE, "w") as file:
    json.dump(label_map, file, indent=4)

print("Face recognition model trained successfully!")
print("Students trained:", len(label_map))
print("Total images:", len(faces))
