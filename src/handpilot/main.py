"""Entry point.

    python -m handpilot          open the camera preview
                                 m: turn mouse control on/off   q or Esc: quit
    python -m handpilot --check  check the environment and exit
"""

import argparse
import os

import cv2

from handpilot import __version__
from handpilot.camera import Camera, FpsCounter
from handpilot.cursor import CursorController
from handpilot.hand_tracker import DEFAULT_MODEL, INDEX_TIP, HandTracker, draw_hand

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
    cursor = CursorController()
    mouse_on = False  # start off so you don't lose the mouse right away
    print(f"Screen {cursor.screen_w}x{cursor.screen_h}. Press 'm' to turn mouse control on/off.")

    with Camera(camera_index) as camera, HandTracker() as tracker:
        while True:
            frame = camera.read()
            if frame is None:
                print("Camera stopped sending frames")
                break
            h, w = frame.shape[:2]

            top_left, bottom_right = cursor.region.pixels(w, h)
            cv2.rectangle(frame, top_left, bottom_right, (255, 0, 255) if mouse_on else (128, 128, 128), 2)

            hands = tracker.detect(frame)
            for hand in hands:
                draw_hand(frame, hand)
                x, y = hand.point(0, w, h)
                cv2.putText(frame, f"{hand.handedness} {hand.score:.2f}", (x - 40, y + 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

            if mouse_on and hands:
                tip_x, tip_y, _ = hands[0].landmarks[INDEX_TIP]
                cursor.move_to(tip_x, tip_y)
                cv2.circle(frame, hands[0].point(INDEX_TIP, w, h), 10, (255, 0, 255), 2)

            cv2.putText(frame, f"FPS: {fps.tick():.0f}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            status, color = ("MOUSE ON", (255, 0, 255)) if mouse_on else ("MOUSE OFF (m)", (128, 128, 128))
            cv2.putText(frame, status, (10, h - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            cv2.imshow(WINDOW_NAME, frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            if key == ord("m"):
                mouse_on = not mouse_on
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
