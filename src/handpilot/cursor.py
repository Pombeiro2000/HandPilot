"""Maps a hand position in the camera image to the desktop cursor."""

import time
from dataclasses import dataclass

from pynput.mouse import Button, Controller
from Xlib import display as xdisplay

from handpilot.smoothing import PointSmoother


def screen_size() -> tuple[int, int]:
    """Size of the whole X11 screen (all monitors together)."""
    d = xdisplay.Display()
    try:
        screen = d.screen()
        return screen.width_in_pixels, screen.height_in_pixels
    finally:
        d.close()


@dataclass
class ActiveRegion:
    """Part of the camera image that maps to the whole screen.

    Your fingertip rarely reaches the edges of the image, so only an inner box is used:
    moving the finger to the edge of this box already takes the cursor to the edge of
    the screen. Values are fractions of the image (0..1).
    """

    left: float = 0.15
    top: float = 0.15
    right: float = 0.85
    bottom: float = 0.70

    def to_unit(self, x: float, y: float) -> tuple[float, float]:
        """Convert image coords (0..1) to 0..1 inside the region, clamped."""
        u = (x - self.left) / (self.right - self.left)
        v = (y - self.top) / (self.bottom - self.top)
        return min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0)

    def pixels(self, width: int, height: int) -> tuple[tuple[int, int], tuple[int, int]]:
        return ((int(self.left * width), int(self.top * height)),
                (int(self.right * width), int(self.bottom * height)))


class CursorController:
    def __init__(self, region: ActiveRegion | None = None, smoother: PointSmoother | None = None):
        self.region = region or ActiveRegion()
        self.smoother = smoother or PointSmoother()
        self.smoothing = True
        self.screen_w, self.screen_h = screen_size()
        self._mouse = Controller()

    def move_to(self, x: float, y: float) -> tuple[int, int]:
        """Move the cursor to the screen point matching image coords (0..1)."""
        u, v = self.region.to_unit(x, y)
        px = u * (self.screen_w - 1)
        py = v * (self.screen_h - 1)
        if self.smoothing:
            px, py = self.smoother(px, py, time.monotonic())
        sx, sy = round(px), round(py)
        self._mouse.position = (sx, sy)
        return sx, sy

    def reset(self) -> None:
        """Forget the previous position (call when the hand is lost), so the cursor
        doesn't glide from the old spot when the hand comes back."""
        self.smoother.reset()

    def click(self, button: str = "left") -> None:
        self._mouse.click(Button.left if button == "left" else Button.right)

    def press(self) -> None:
        self._mouse.press(Button.left)

    def release(self) -> None:
        self._mouse.release(Button.left)

    def scroll(self, steps: int) -> None:
        """Positive = up, negative = down."""
        self._mouse.scroll(0, steps)
