"""Hand landmark detection with MediaPipe HandLandmarker.

MediaPipe returns 21 points per hand, normalised to 0..1 (x, y) relative to the image:
    0 wrist
    1-4 thumb   5-8 index   9-12 middle   13-16 ring   17-20 pinky
The last point of each finger (4, 8, 12, 16, 20) is the fingertip.
"""

import os
import time
from dataclasses import dataclass

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision

DEFAULT_MODEL = os.environ.get("HANDPILOT_MODEL", "/app/models/hand_landmarker.task")

# Pairs of landmark indices joined by a line when drawing the hand
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),            # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),            # index
    (5, 9), (9, 10), (10, 11), (11, 12),       # middle
    (9, 13), (13, 14), (14, 15), (15, 16),     # ring
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),  # pinky + palm
]
FINGERTIPS = (4, 8, 12, 16, 20)
THUMB_TIP, INDEX_TIP, MIDDLE_TIP = 4, 8, 12


@dataclass
class Hand:
    landmarks: list[tuple[float, float, float]]  # 21 (x, y, z), x/y normalised 0..1
    handedness: str                               # "Left" or "Right"
    score: float

    def point(self, index: int, width: int, height: int) -> tuple[int, int]:
        """Landmark position in pixels."""
        x, y, _ = self.landmarks[index]
        return int(x * width), int(y * height)


class HandTracker:
    def __init__(self, model_path: str = DEFAULT_MODEL, max_hands: int = 1,
                 min_detection_confidence: float = 0.6, min_tracking_confidence: float = 0.5):
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Hand model not found: {model_path}")
        options = vision.HandLandmarkerOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=model_path),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self._last_ts = 0

    def detect(self, frame_bgr: np.ndarray) -> list[Hand]:
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        # VIDEO mode needs strictly increasing timestamps
        ts = max(int(time.monotonic() * 1000), self._last_ts + 1)
        self._last_ts = ts
        result = self._landmarker.detect_for_video(image, ts)

        hands = []
        for landmarks, handedness in zip(result.hand_landmarks, result.handedness):
            category = handedness[0]
            hands.append(Hand(
                landmarks=[(lm.x, lm.y, lm.z) for lm in landmarks],
                handedness=category.category_name,
                score=category.score,
            ))
        return hands

    def close(self) -> None:
        self._landmarker.close()

    def __enter__(self) -> "HandTracker":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def draw_hand(frame: np.ndarray, hand: Hand) -> None:
    h, w = frame.shape[:2]
    points = [hand.point(i, w, h) for i in range(len(hand.landmarks))]
    for a, b in HAND_CONNECTIONS:
        cv2.line(frame, points[a], points[b], (255, 255, 255), 2)
    for i, p in enumerate(points):
        color = (0, 0, 255) if i in FINGERTIPS else (0, 200, 0)
        cv2.circle(frame, p, 5, color, -1)
