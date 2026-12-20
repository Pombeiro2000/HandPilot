"""Entry point.

    python -m handpilot          open the camera preview (q or Esc to quit)
    python -m handpilot --check  check the environment and exit
"""

import argparse
import os

import cv2

from handpilot import __version__
from handpilot.camera import Camera, FpsCounter
from handpilot.hand_tracker import DEFAULT_MODEL, HandTracker, draw_hand

WINDOW_NAME = "HandPilot"


def check_environment(camera_index: int) -> None:
    import mediapipe as mp

    print(f"OpenCV    {cv2.__version__}")
    print(f"MediaPipe {mp.__version__}")
    print(f"DISPLAY   {os.environ.get('DISPLAY', '(not set)')}")

    cap = cv2.VideoCapture(camera_index)
    ok = cap.isOpened()
    cap.release()
    print(f"Camera {camera_index}  {'OK' if ok else 'NOT FOUND'}")
    print(f"Model     {'OK' if os.path.exists(DEFAULT_MODEL) else 'NOT FOUND'} ({DEFAULT_MODEL})")


def run_preview(camera_index: int) -> None:
    fps = FpsCounter()
    with Camera(camera_index) as camera, HandTracker() as tracker:
        while True:
            frame = camera.read()
            if frame is None:
                print("Camera stopped sending frames")
                break

            for hand in tracker.detect(frame):
                draw_hand(frame, hand)
                x, y = hand.point(0, frame.shape[1], frame.shape[0])
                cv2.putText(frame, f"{hand.handedness} {hand.score:.2f}", (x - 40, y + 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

            cv2.putText(frame, f"FPS: {fps.tick():.0f}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow(WINDOW_NAME, frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                break 
    cv2.destroyAllWindows()


def main() -> None:
    parser = argparse.ArgumentParser(prog="handpilot")
    parser.add_argument("--check", action="store_true", help="check the environment and exit")
    parser.add_argument("--camera", type=int, default=int(os.environ.get("HANDPILOT_CAMERA", "0")),
                        help="camera index (default: $HANDPILOT_CAMERA or 0)")
    args = parser.parse_args()

    print(f"HandPilot v{__version__}")
    if args.check:
        check_environment(args.camera)
    else:
        run_preview(args.camera)


if __name__ == "__main__":
    main()
