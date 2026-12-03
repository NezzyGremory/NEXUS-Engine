"""Milestone 1 demo: window, keyboard/mouse input, frame time and FPS.

    python examples/window_demo/main.py [--frames N] [--headless]

Esc or the window close button quits. Press Space/click/scroll to see input
events logged. FPS and frame time are logged once a second and shown in the
window title.
"""

from __future__ import annotations

import argparse

from engine.core.application import Application
from engine.core.logger import configure_logging, get_logger
from engine.core.settings import AppConfig
from engine.platform.events import KeyDown, MouseButtonDown, MouseWheel
from engine.platform.keys import Key, MouseButton

log = get_logger("demo")


class WindowDemo(Application):
    def on_init(self) -> None:
        self._since_report = 0.0
        self._fixed_steps = 0
        self.bus.subscribe(KeyDown, self._on_key)
        self.bus.subscribe(MouseButtonDown, self._on_click)
        self.bus.subscribe(MouseWheel, self._on_wheel)
        log.info("Esc quits. Try keys, mouse clicks and the wheel.")

    def _on_key(self, event: KeyDown) -> None:
        log.info("key down: %s", event.key.name)

    def _on_click(self, event: MouseButtonDown) -> None:
        log.info("mouse %s at (%d, %d)", event.button.name, event.x, event.y)

    def _on_wheel(self, event: MouseWheel) -> None:
        log.info("wheel: %+.1f", event.dy)

    def on_fixed_update(self, dt: float) -> None:
        self._fixed_steps += 1

    def on_update(self, dt: float) -> None:
        if self.input.was_key_pressed(Key.ESCAPE):
            self.request_quit()
        if self.input.is_mouse_button_down(MouseButton.LEFT):
            dx, dy = self.input.mouse_delta
            if dx or dy:
                log.debug("dragging: delta=(%d, %d)", dx, dy)

        self._since_report += dt
        if self._since_report >= 1.0:
            self._since_report = 0.0
            clock = self.clock
            self.window.title = f"{self.config.title} - {clock.fps:5.1f} FPS"
            log.info(
                "fps=%.1f frame=%.2fms fixed_steps=%d dropped=%.3fs mouse=%s",
                clock.fps,
                clock.average_frame_time * 1000,
                self._fixed_steps,
                clock.dropped_time,
                self.input.mouse_position,
            )
            self._fixed_steps = 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frames", type=int, default=None, help="exit after N frames")
    parser.add_argument("--headless", action="store_true", help="use the headless backend")
    args = parser.parse_args()

    configure_logging("INFO")
    config = AppConfig(
        title="NEXUS - Milestone 1 demo",
        backend="headless" if args.headless else "pygame",
    )
    WindowDemo(config).run(max_frames=args.frames)


if __name__ == "__main__":
    main()
