"""Entry point.

    python -m handpilot          open the camera preview
                                 m: turn mouse control on/off   q or Esc: quit
                                 quick pinch thumb+index: left click   hold it: drag
                                 pinch thumb+middle: right click
                                 index+middle up, move hand up/down: scroll
                                 s: smoothing on/off   + / -: more / less smoothing
    python -m handpilot --check  check the environment and exit
"""

import argparse
import os
import time

import cv2

from handpilot import __version__
from handpilot.camera import Camera, FpsCounter
from handpilot.cursor import CursorController
from handpilot.gestures import GestureEngine, GestureOutput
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


STATE_COLORS = {
    "move": (255, 0, 255),
    "pinch_left": (0, 255, 255),
    "pinch_right": (0, 255, 255),
    "drag": (0, 128, 255),
    "scroll": (255, 200, 0),
}


def apply_output(cursor: CursorController, out: GestureOutput) -> bool:
    """Send the gesture output to the mouse. Returns True if a button action happened."""
    if out.move:
        cursor.move_to(*out.move)
    for action in out.actions:
        if action == "left_click":
            cursor.click("left")
        elif action == "right_click":
            cursor.click("right")
        elif action == "press":
            cursor.press()
        elif action == "release":
            cursor.release()
    if out.scroll:
        cursor.scroll(out.scroll)
    return bool(out.actions)


def run_preview(camera_index: int) -> None:
    fps = FpsCounter()
    cursor = CursorController()
    gestures = GestureEngine()
    label, label_until = "", 0.0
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

            hand = hands[0] if hands else None
            now = time.monotonic()

            if mouse_on:
                out = gestures.update(hand, now)
                if apply_output(cursor, out):
                    label, label_until = " ".join(out.actions).upper().replace("_", " "), now + 0.6
                if hand:
                    cv2.circle(frame, hand.point(INDEX_TIP, w, h), 10, STATE_COLORS[gestures.state], 2)
                    cv2.putText(frame, gestures.state.upper(), (10, 85),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, STATE_COLORS[gestures.state], 2)
                    if gestures.state == "scroll":
                        y = int(gestures.scroller.anchor_y * h)
                        cv2.line(frame, (0, y), (w, y), STATE_COLORS["scroll"], 1)
            else:
                apply_output(cursor, gestures.reset())
            if not hand:
                cursor.reset()

            if now < label_until:
                cv2.putText(frame, label, (w - 200, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            if hand:
                cv2.putText(frame, f"pinch L {gestures.left.ratio:.2f}  R {gestures.right.ratio:.2f}", (10, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

            cv2.putText(frame, f"FPS: {fps.tick():.0f}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            status, color = ("MOUSE ON", (255, 0, 255)) if mouse_on else ("MOUSE OFF (m)", (128, 128, 128))
            cv2.putText(frame, status, (10, h - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            smooth = f"smooth {cursor.smoother.min_cutoff:.2f} (s, +/-)" if cursor.smoothing else "smooth OFF (s)"
            cv2.putText(frame, smooth, (w - 230, h - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            cv2.imshow(WINDOW_NAME, frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            if key == ord("m"):
                mouse_on = not mouse_on
            if key == ord("s"):
                cursor.smoothing = not cursor.smoothing
                cursor.reset()
            # min_cutoff: lower = smoother. "+" means more smoothing, so it lowers the value.
            if key in (ord("+"), ord("=")):
                cursor.smoother.min_cutoff = max(0.1, cursor.smoother.min_cutoff - 0.2)
            if key == ord("-"):
                cursor.smoother.min_cutoff = min(5.0, cursor.smoother.min_cutoff + 0.2)
            if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                break 
        apply_output(cursor, gestures.reset())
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
