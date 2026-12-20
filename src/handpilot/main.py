"""Entry point. For now it only checks that the environment is ready."""

import os

from handpilot import __version__


def check_environment() -> None:
    import cv2
    import mediapipe as mp

    print(f"OpenCV    {cv2.__version__}")
    print(f"MediaPipe {mp.__version__}")
    print(f"DISPLAY   {os.environ.get('DISPLAY', '(not set)')}")

    camera_index = int(os.environ.get("HANDPILOT_CAMERA", "0"))
    cap = cv2.VideoCapture(camera_index)
    ok = cap.isOpened()
    cap.release()
    print(f"Camera {camera_index}  {'OK' if ok else 'NOT FOUND'}")


def main() -> None:
    print(f"HandPilot v{__version__}")
    check_environment()


if __name__ == "__main__":
    main()
