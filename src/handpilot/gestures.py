"""Gesture detection from hand landmarks.

Pinch = the tip of the thumb touching the tip of another finger.
    thumb + index  -> left click
    thumb + middle -> right click
"""

import math
import time
from dataclasses import dataclass

from handpilot.hand_tracker import INDEX_TIP, MIDDLE_TIP, THUMB_TIP, Hand

WRIST, MIDDLE_MCP = 0, 9  # used to measure the hand size


def _distance(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def pinch_ratio(hand: Hand, finger_tip: int) -> float:
    """Thumb-to-finger distance divided by the hand size.

    Dividing by the hand size makes the value the same whether the hand is close to
    the camera (big) or far away (small).
    """
    lm = hand.landmarks
    hand_size = _distance(lm[WRIST], lm[MIDDLE_MCP])
    if hand_size == 0:
        return math.inf
    return _distance(lm[THUMB_TIP], lm[finger_tip]) / hand_size


@dataclass
class PinchDetector:
    """Detects one pinch (thumb + finger_tip) with hysteresis.

    Hysteresis means two thresholds: fingers must get closer than `press` to start a
    pinch and further apart than `release` to end it. With a single threshold the
    value would flicker around it and produce many clicks.
    """

    finger_tip: int
    press: float = 0.25
    release: float = 0.40
    cooldown: float = 0.3  # seconds between two pinches

    pinched: bool = False
    ratio: float = math.inf
    _last_pinch: float = 0.0

    def update(self, hand: Hand | None) -> bool:
        """Feed a new frame. Returns True only on the frame where the pinch starts."""
        if hand is None:
            self.pinched = False
            self.ratio = math.inf
            return False

        self.ratio = pinch_ratio(hand, self.finger_tip)
        if self.pinched:
            if self.ratio > self.release:
                self.pinched = False
            return False

        now = time.monotonic()
        if self.ratio < self.press and now - self._last_pinch > self.cooldown:
            self.pinched = True
            self._last_pinch = now
            return True
        return False


class ClickGestures:
    """Left and right click gestures together."""

    def __init__(self):
        self.left = PinchDetector(INDEX_TIP)
        self.right = PinchDetector(MIDDLE_TIP)

    def update(self, hand: Hand | None) -> str | None:
        """Returns "left", "right" or None for this frame."""
        left = self.left.update(hand)
        right = self.right.update(hand)
        if left and not self.right.pinched:
            return "left"
        if right and not self.left.pinched:
            return "right"
        return None

    @property
    def any_pinched(self) -> bool:
        return self.left.pinched or self.right.pinched
