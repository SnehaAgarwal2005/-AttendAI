
import base64
import json
import threading
from pathlib import Path

import cv2
import numpy as np
import db

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"

DETECTION_MODEL = MODEL_DIR / "face_detection_yunet_2023mar.onnx"
RECOGNITION_MODEL = MODEL_DIR / "face_recognition_sface_2021dec.onnx"

MODEL_VERSION = "sface_v1"
MATCH_THRESHOLD = 0.45

detector = cv2.FaceDetectorYN.create(
    str(DETECTION_MODEL),
    "",
    (320, 320),
    0.9,
    0.3,
    5000
)

recognizer = cv2.FaceRecognizerSF.create(
    str(RECOGNITION_MODEL),
    ""
)

model_lock = threading.Lock()


def encoding_from_data_url(data_url):
    try:
        encoded = data_url.split(",", 1)[1]
        raw = base64.b64decode(encoded)

        image = cv2.imdecode(
            np.frombuffer(raw, np.uint8),
            cv2.IMREAD_COLOR
        )

        if image is None:
            return None, "Could not read camera image."

        height, width = image.shape[:2]

        with model_lock:
            detector.setInputSize((width, height))
            _, faces = detector.detect(image)

            if faces is None:
                return None, "No face detected. Look at the camera."

            if len(faces) != 1:
                return None, "Please show exactly one face."

            aligned_face = recognizer.alignCrop(
                image, faces[0]
            )

            feature = recognizer.feature(aligned_face)
            feature = feature.flatten().astype(np.float32)

        norm = np.linalg.norm(feature)

        if norm == 0 or not np.isfinite(feature).all():
            return None, "Invalid facial embedding."

        feature = feature / norm

        # Version marker distinguishes new SFace
        # embeddings from old dlib embeddings.
        encoding = np.concatenate(
            ([1.0], feature)
        )

        return encoding, None

    except (ValueError, IndexError, TypeError):
        return None, "Invalid image data."

    except cv2.error as error:
        print("OpenCV error:", error)
        return None, "Face processing failed. Try again."


def identify(encoding, tolerance=MATCH_THRESHOLD):
    users = db.all_users()

    if not users:
        return None, "No registered users. Register first."

    encoding = np.asarray(encoding, dtype=np.float32)

    best_user = None
    best_score = -1.0

    for user in users:
        try:
            known = np.asarray(
                json.loads(user["encoding"]),
                dtype=np.float32
            )

            # Skip incompatible old embeddings.
            if known.shape != encoding.shape:
                continue

            if known[0] != 1.0:
                continue

            known_feature = known[1:]
            current_feature = encoding[1:]

            norm = np.linalg.norm(known_feature)

            if norm == 0 or not np.isfinite(known_feature).all():
                continue

            score = float(
                np.dot(
                    known_feature / norm,
                    current_feature
                )
            )

            if score > best_score:
                best_score = score
                best_user = user

        except (ValueError, TypeError, IndexError):
            continue

    if best_user is None:
        return None, "Please register your face with the new AI model."

    if best_score >= tolerance:
        print("Face match score:", round(best_score, 4))
        return best_user, None

    return None, "Face not recognized."
