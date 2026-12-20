"""Webcam capture."""

import time

import cv2
import numpy as np


class Camera:
    """Reads frames from a webcam, mirrored so movements feel natural."""

    def __init__(self, index: int = 0, width: int = 640, height: int = 480, mirror: bool = True):
        self.mirror = mirror
        self._cap = cv2.VideoCapture(index)
        if not self._cap.isOpened():
            raise RuntimeError(f"Could not open camera {index}")
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    def read(self) -> np.ndarray | None:
        ok, frame = self._cap.read()
        if not ok:
            return None
        return cv2.flip(frame, 1) if self.mirror else frame

    def release(self) -> None:
        self._cap.release()

    def __enter__(self) -> "Camera":
        return self

    def __exit__(self, *exc) -> None:
        self.release()


class FpsCounter:
    """Frames per second, smoothed so the number doesn't jump around."""

    def __init__(self, smoothing: float = 0.9):
        self.smoothing = smoothing
        self.fps = 0.0
        self._last = time.perf_counter()

    def tick(self) -> float:
        now = time.perf_counter()
        dt = now - self._last
        self._last = now
        if dt > 0:
            current = 1.0 / dt
            self.fps = current if self.fps == 0 else self.smoothing * self.fps + (1 - self.smoothing) * current
        return self.fps
