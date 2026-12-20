"""Cursor smoothing with the One Euro Filter.

Hand tracking jitters by a few pixels every frame. A plain average would hide the
jitter but make the cursor lag behind fast movements. The One Euro Filter adapts:
    slow movement -> strong smoothing (steady cursor, precise pointing)
    fast movement -> light smoothing (no lag)

Reference: Casiez, Roussel & Vogel, "1€ Filter", CHI 2012.
"""

import math


def _alpha(cutoff: float, dt: float) -> float:
    """Weight of the new value for a low-pass filter with the given cutoff (Hz)."""
    tau = 1.0 / (2 * math.pi * cutoff)
    return 1.0 / (1.0 + tau / dt)


class OneEuroFilter:
    """Filters one value (e.g. the x coordinate).

    min_cutoff: smoothing when still. Lower = smoother but more lag.
    beta:       how fast smoothing drops as speed rises. Higher = less lag when moving fast.
    d_cutoff:   smoothing of the speed estimate itself.
    """

    def __init__(self, min_cutoff: float = 1.0, beta: float = 0.007, d_cutoff: float = 1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.reset()

    def reset(self) -> None:
        self._x: float | None = None
        self._dx = 0.0
        self._t: float | None = None

    def __call__(self, x: float, t: float) -> float:
        if self._x is None or self._t is None or t <= self._t:
            self._x, self._t = x, t
            return x

        dt = t - self._t
        self._t = t

        dx = (x - self._x) / dt
        self._dx += _alpha(self.d_cutoff, dt) * (dx - self._dx)

        cutoff = self.min_cutoff + self.beta * abs(self._dx)
        self._x += _alpha(cutoff, dt) * (x - self._x)
        return self._x


class PointSmoother:
    """Smooths a 2D screen point and ignores tiny movements (dead zone)."""

    def __init__(self, min_cutoff: float = 1.0, beta: float = 0.007, dead_zone: float = 3.0):
        self.fx = OneEuroFilter(min_cutoff, beta)
        self.fy = OneEuroFilter(min_cutoff, beta)
        self.dead_zone = dead_zone
        self._last: tuple[float, float] | None = None

    @property
    def min_cutoff(self) -> float:
        return self.fx.min_cutoff

    @min_cutoff.setter
    def min_cutoff(self, value: float) -> None:
        self.fx.min_cutoff = self.fy.min_cutoff = value

    def reset(self) -> None:
        self.fx.reset()
        self.fy.reset()
        self._last = None

    def __call__(self, x: float, y: float, t: float) -> tuple[float, float]:
        sx, sy = self.fx(x, t), self.fy(y, t)
        if self._last is not None and math.hypot(sx - self._last[0], sy - self._last[1]) < self.dead_zone:
            return self._last
        self._last = (sx, sy)
        return sx, sy
