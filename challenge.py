import secrets
import time
from threading import Lock

import liveness
import face_utils

challenges = {}
challenge_lock = Lock()

EXPIRY_SECONDS = 45


def create_challenge(student_id, session_id):

    with challenge_lock:

        now = time.monotonic()

        for key in list(challenges):
            if challenges[key]["expires"] < now:
                del challenges[key]

        challenge_id = secrets.token_urlsafe(32)

        challenges[challenge_id] = {
            "student_id": int(student_id),
            "session_id": int(session_id),
            "expires": now + EXPIRY_SECONDS,
            "stage": 0
        }

    return challenge_id


def verify_frame(challenge_id, student_id,
                 session_id, face_user_id, image):

    with challenge_lock:

        challenge = challenges.get(challenge_id)

        if not challenge:
            return False, "Challenge unavailable."

        if challenge["expires"] < time.monotonic():
            challenges.pop(challenge_id, None)
            return False, "Challenge expired."

        if (
            challenge["student_id"] != int(student_id)
            or challenge["session_id"] != int(session_id)
        ):
            return False, "Invalid challenge."

        scores, error = liveness.analyze_face(image)

        if error:
            return False, error

        encoding, error = (
            face_utils.encoding_from_data_url(image)
        )

        if error:
            return False, error

        user, error = face_utils.identify(encoding)

        if (
            error or user is None
            or int(user["id"]) != int(face_user_id)
        ):
            return False, "Face identity mismatch."

        stage = challenge["stage"]

        if stage == 0:
            if liveness.mouth_closed(scores):
                challenge["stage"] = 1
                return False, "Open your mouth."

            return False, "Close your mouth."

        if stage == 1:
            if liveness.mouth_open(scores):
                challenge["stage"] = 2
                return False, "Close your mouth again."

            return False, "Open your mouth."

        if stage == 2:
            if liveness.mouth_closed(scores):
                challenge["stage"] = 3
                return True, "Liveness verified."

            return False, "Close your mouth again."

        return True, "Liveness verified."


def consume_challenge(challenge_id,
                      student_id, session_id):

    with challenge_lock:

        challenge = challenges.get(challenge_id)

        if not challenge:
            return False

        if (
            challenge["expires"] < time.monotonic()
            or challenge["student_id"] != int(student_id)
            or challenge["session_id"] != int(session_id)
            or challenge["stage"] != 3
        ):
            return False

        challenges.pop(challenge_id, None)

        return True
