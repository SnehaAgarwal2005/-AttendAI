import cv2
import base64
import numpy as np
import mediapipe as mp

from pathlib import Path
from threading import Lock
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

MODEL_PATH = (
    Path(__file__).resolve().parent
    / "models"
    / "face_landmarker.task"
)

options = vision.FaceLandmarkerOptions(
    base_options=python.BaseOptions(
        model_asset_path=str(MODEL_PATH)
    ),
    running_mode=vision.RunningMode.IMAGE,
    num_faces=2,
    output_face_blendshapes=True
)

detector = vision.FaceLandmarker.create_from_options(
    options
)

detector_lock = Lock()


def analyze_face(data_url):

    try:
        raw = base64.b64decode(
            data_url.split(",", 1)[1],
            validate=True
        )

        image = cv2.imdecode(
            np.frombuffer(raw, dtype=np.uint8),
            cv2.IMREAD_COLOR
        )

        if image is None:
            return None, "Invalid image."

        rgb = cv2.cvtColor(
            image, cv2.COLOR_BGR2RGB
        )

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        with detector_lock:
            result = detector.detect(mp_image)

        if len(result.face_landmarks) != 1:
            return None, "Exactly one face required."

        scores = {
            item.category_name: float(item.score)
            for item in result.face_blendshapes[0]
        }

        return {
            "left_blink": scores.get(
                "eyeBlinkLeft", 0.0
            ),
            "right_blink": scores.get(
                "eyeBlinkRight", 0.0
            ),
            "mouth_open": scores.get(
                "jawOpen", 0.0
            )
        }, None

    except Exception:
        return None, "Face analysis failed."


def eyes_closed(scores):

    return (
        scores["left_blink"] > 0.40
        and scores["right_blink"] > 0.40
    )


def eyes_open(scores):

    return (
        scores["left_blink"] < 0.25
        and scores["right_blink"] < 0.25
    )


def mouth_open(scores):

    return scores["mouth_open"] > 0.55


def mouth_closed(scores):

    return scores["mouth_open"] < 0.20

