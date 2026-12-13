import cv2
import base64
import liveness

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    raise RuntimeError("Camera unavailable.")

try:
    while True:
        ok, frame = cap.read()

        if not ok:
            break

        encoded, buffer = cv2.imencode(".jpg", frame)

        if not encoded:
            continue

        image = (
            "data:image/jpeg;base64,"
            + base64.b64encode(buffer).decode()
        )

        scores, error = liveness.analyze_face(image)

        status = error or "Face detected"
        color = (0, 255, 0)

        if scores:
            if liveness.eyes_closed(scores):
                status = "Blink detected"

            elif liveness.mouth_open(scores):
                status = "Mouth open detected"

            else:
                status = "Eyes open - Face detected"
        else:
            color = (0, 0, 255)

        cv2.putText(
            frame, status, (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7, color, 2
        )

        cv2.imshow("AttendAI Liveness Test", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    cap.release()
    cv2.destroyAllWindows()
