"""Validated RGBA colour. Channels are integers 0-255."""

from __future__ import annotations

from dataclasses import dataclass


def _check_channel(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"colour channel {name} must be an int, got {value!r}")
    if not 0 <= value <= 255:
        raise ValueError(f"colour channel {name} must be in 0..255, got {value}")


@dataclass(frozen=True, slots=True)
class Color:
    r: int
    g: int
    b: int
    a: int = 255

    def __post_init__(self) -> None:
        for name in ("r", "g", "b", "a"):
            _check_channel(name, getattr(self, name))

    @classmethod
    def from_floats(cls, r: float, g: float, b: float, a: float = 1.0) -> Color:
        """Build from 0.0-1.0 channels (rounded to the nearest 0-255 value)."""
        for name, v in (("r", r), ("g", g), ("b", b), ("a", a)):
            if not 0.0 <= v <= 1.0:
                raise ValueError(f"float channel {name} must be in 0..1, got {v}")
        return cls(round(r * 255), round(g * 255), round(b * 255), round(a * 255))

    @classmethod
    def from_hex(cls, text: str) -> Color:
        """Parse ``#RGB``, ``#RRGGBB`` or ``#RRGGBBAA`` (the ``#`` is optional)."""
        digits = text.removeprefix("#")
        if len(digits) == 3:
            digits = "".join(ch * 2 for ch in digits)
        if len(digits) not in (6, 8):
            raise ValueError(f"invalid hex colour {text!r}")
        try:
            values = [int(digits[i : i + 2], 16) for i in range(0, len(digits), 2)]
        except ValueError as exc:
            raise ValueError(f"invalid hex colour {text!r}") from exc
        return cls(*values)

    @property
    def rgb(self) -> tuple[int, int, int]:
        return (self.r, self.g, self.b)

    @property
    def rgba(self) -> tuple[int, int, int, int]:
        return (self.r, self.g, self.b, self.a)

    def to_hex(self) -> str:
        """``#RRGGBB`` when opaque, otherwise ``#RRGGBBAA``."""
        base = f"#{self.r:02x}{self.g:02x}{self.b:02x}"
        return base if self.a == 255 else f"{base}{self.a:02x}"

    def with_alpha(self, a: int) -> Color:
        return Color(self.r, self.g, self.b, a)

    def lerp(self, other: Color, t: float) -> Color:
        """Linear blend towards ``other``; ``t`` is clamped to 0..1."""
        t = min(1.0, max(0.0, t))
        return Color(*(round(a + (b - a) * t) for a, b in zip(self.rgba, other.rgba, strict=True)))


BLACK = Color(0, 0, 0)
WHITE = Color(255, 255, 255)
RED = Color(220, 50, 47)
GREEN = Color(80, 200, 120)
BLUE = Color(65, 105, 225)
YELLOW = Color(250, 210, 60)
GRAY = Color(128, 128, 128)
TRANSPARENT = Color(0, 0, 0, 0)
