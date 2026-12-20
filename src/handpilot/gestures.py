"""Gesture detection from hand landmarks.

    point with the index finger       -> move the cursor
    quick pinch thumb + index         -> left click
    hold pinch thumb + index          -> drag (left button held until you open the fingers)
    pinch thumb + middle              -> right click
    index + middle up, ring + pinky down, then move the hand up/down -> scroll
"""

import math
from dataclasses import dataclass, field

from handpilot.hand_tracker import INDEX_TIP, MIDDLE_TIP, THUMB_TIP, Hand

WRIST, MIDDLE_MCP = 0, 9  # used to measure the hand size
INDEX_PIP, MIDDLE_PIP, RING_PIP, RING_TIP, PINKY_PIP, PINKY_TIP = 6, 10, 14, 16, 18, 20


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


def finger_extended(hand: Hand, tip: int, pip: int) -> bool:
    """A finger is extended when its tip is further from the wrist than its middle joint."""
    lm = hand.landmarks
    return _distance(lm[WRIST], lm[tip]) > _distance(lm[WRIST], lm[pip]) * 1.1


def is_scroll_pose(hand: Hand) -> bool:
    """Index and middle up, ring and pinky folded, thumb away from both."""
    return (finger_extended(hand, INDEX_TIP, INDEX_PIP)
            and finger_extended(hand, MIDDLE_TIP, MIDDLE_PIP)
            and not finger_extended(hand, RING_TIP, RING_PIP)
            and not finger_extended(hand, PINKY_TIP, PINKY_PIP)
            and pinch_ratio(hand, INDEX_TIP) > 0.5
            and pinch_ratio(hand, MIDDLE_TIP) > 0.5)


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
    _last_pinch: float = -math.inf

    def update(self, hand: Hand | None, now: float) -> str | None:
        """Feed a new frame. Returns "down" when the pinch starts, "up" when it ends."""
        if hand is None:
            self.ratio = math.inf
            if self.pinched:
                self.pinched = False
                return "up"
            return None

        self.ratio = pinch_ratio(hand, self.finger_tip)
        if self.pinched:
            if self.ratio > self.release:
                self.pinched = False
                return "up"
            return None

        if self.ratio < self.press and now - self._last_pinch > self.cooldown:
            self.pinched = True
            self._last_pinch = now
            return "down"
        return None


@dataclass
class ScrollGesture:
    """Joystick-style scroll: the further the hand moves from where the gesture started,
    the faster it scrolls. Hand up = scroll up."""

    dead_zone: float = 0.03   # image fraction around the start point with no scroll
    speed: float = 100.0      # scroll steps per second per image fraction
    anchor_y: float = 0.0
    _acc: float = 0.0
    _last_t: float = 0.0

    @staticmethod
    def _y(hand: Hand) -> float:
        return (hand.landmarks[INDEX_TIP][1] + hand.landmarks[MIDDLE_TIP][1]) / 2

    def start(self, hand: Hand, now: float) -> None:
        self.anchor_y = self._y(hand)
        self._acc = 0.0
        self._last_t = now

    def update(self, hand: Hand, now: float) -> int:
        """Returns whole scroll steps for this frame (positive = up)."""
        dt, self._last_t = now - self._last_t, now
        offset = self.anchor_y - self._y(hand)  # image y grows downwards
        if abs(offset) > self.dead_zone:
            rate = (abs(offset) - self.dead_zone) * self.speed
            self._acc += math.copysign(rate * dt, offset)
        steps = int(self._acc)
        self._acc -= steps
        return steps


@dataclass
class GestureOutput:
    move: tuple[float, float] | None = None  # where the cursor should go (image coords 0..1)
    actions: list[str] = field(default_factory=list)  # left_click, right_click, press, release
    scroll: int = 0


class GestureEngine:
    """Turns hand landmarks into mouse actions, one frame at a time.

    States:
        move        index finger moves the cursor
        pinch_left  thumb + index closed, waiting: quick release = click, hold = drag
        drag        left button held, cursor follows the hand
        pinch_right thumb + middle closed (right click already sent)
        scroll      scroll pose held
    """

    def __init__(self, hold_time: float = 0.35):
        self.hold_time = hold_time
        self.left = PinchDetector(INDEX_TIP)
        self.right = PinchDetector(MIDDLE_TIP)
        self.scroller = ScrollGesture()
        self.state = "move"
        self._pinch_start = 0.0
        self._last_tip = (0.5, 0.5)
        self._drag_offset = (0.0, 0.0)

    def reset(self) -> GestureOutput:
        """Go back to the idle state, releasing the button if a drag was in progress."""
        out = GestureOutput(actions=["release"] if self.state == "drag" else [])
        self.left.pinched = self.right.pinched = False
        self.state = "move"
        return out

    def update(self, hand: Hand | None, now: float) -> GestureOutput:
        if hand is None:
            return self.reset()

        out = GestureOutput()
        left = self.left.update(hand, now)
        right = self.right.update(hand, now)
        tip = hand.landmarks[INDEX_TIP][:2]

        if self.state == "move":
            if is_scroll_pose(hand):
                self.state = "scroll"
                self.scroller.start(hand, now)
            elif left == "down":
                # Freeze the cursor: closing the fingers moves the index tip,
                # and the click would land in the wrong place.
                self.state = "pinch_left"
                self._pinch_start = now
            elif right == "down":
                self.state = "pinch_right"
                out.actions.append("right_click")
            else:
                out.move = self._last_tip = tip

        elif self.state == "pinch_left":
            if left == "up":
                out.actions.append("left_click")
                self.state = "move"
            elif now - self._pinch_start >= self.hold_time:
                out.actions.append("press")
                self.state = "drag"
                # Keep the cursor where it was frozen instead of jumping to the
                # (moved) fingertip: follow the hand relative to that point.
                self._drag_offset = (self._last_tip[0] - tip[0], self._last_tip[1] - tip[1])
                out.move = self._last_tip

        elif self.state == "drag":
            if left == "up":
                out.actions.append("release")
                self.state = "move"
            else:
                out.move = (tip[0] + self._drag_offset[0], tip[1] + self._drag_offset[1])

        elif self.state == "pinch_right":
            if right == "up":
                self.state = "move"

        elif self.state == "scroll":
            if is_scroll_pose(hand):
                out.scroll = self.scroller.update(hand, now)
            else:
                self.state = "move"

        return out
