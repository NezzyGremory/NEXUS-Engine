"""Milestone 2 demo: 2D primitives, transforms and a camera, using only NEXUS APIs.

    python examples/graphics_demo/main.py [--frames N] [--headless]

Controls
    Arrow keys   move the camera           Q / E or mouse wheel   zoom out / in
    W A S D      move the blue player      Space                  pause animation
    R            reset camera              Esc                    quit

The translucent circle follows the mouse in *world* space (screen_to_world).
"""

from __future__ import annotations

import argparse
import math

from engine.core.application import Application
from engine.core.logger import configure_logging, get_logger
from engine.core.settings import AppConfig
from engine.graphics import Color, Renderer, Transform, Vec2
from engine.platform.keys import Key

log = get_logger("graphics_demo")

SKY = Color.from_hex("#14182b")
GRID = Color(255, 255, 255, 28)
AXIS = Color(255, 255, 255, 90)
GROUND = Color.from_hex("#2f6f4f")
ORANGE = Color.from_hex("#f08a24")
TEAL = Color.from_hex("#2ec4b6")
GOLD = Color.from_hex("#ffd166")
PINK = Color.from_hex("#ef476f")
PLAYER = Color.from_hex("#4f8cff")
MOUSE = Color(255, 255, 255, 110)

GRID_STEP = 100
CAMERA_SPEED = 400.0  # screen pixels per second
PLAYER_SPEED = 250.0  # world units per second


def star_points(outer: float, inner: float, tips: int = 5) -> tuple[Vec2, ...]:
    """Vertices of a star centred on the origin, one tip pointing up."""
    points = []
    for i in range(tips * 2):
        radius = outer if i % 2 == 0 else inner
        angle = math.pi / 2 + i * math.pi / tips
        points.append(Vec2(radius * math.cos(angle), radius * math.sin(angle)))
    return tuple(points)


STAR = star_points(60, 26)
TRIANGLE = (Vec2(-30, -25), Vec2(30, -25), Vec2(0, 35))


class GraphicsDemo(Application):
    def on_init(self) -> None:
        self.time = 0.0
        self.paused = False
        self.player = Vec2(0, -150)
        self.mouse_world = Vec2(0, 0)
        self._title_timer = 0.0
        self.renderer.camera.zoom = 1.0
        log.info("Arrows: camera | Q/E or wheel: zoom | WASD: player | Space: pause | Esc: quit")

    # -- update --------------------------------------------------------------
    def on_update(self, dt: float) -> None:
        inp, cam = self.input, self.renderer.camera
        if inp.was_key_pressed(Key.ESCAPE):
            self.request_quit()
        if inp.was_key_pressed(Key.SPACE):
            self.paused = not self.paused
        if inp.was_key_pressed(Key.R):
            cam.position, cam.zoom = Vec2(0, 0), 1.0
        if not self.paused:
            self.time += dt

        # Camera: pan (speed is in screen pixels, so it feels constant at any zoom) and zoom.
        pan = Vec2(
            float(inp.is_key_down(Key.RIGHT)) - float(inp.is_key_down(Key.LEFT)),
            float(inp.is_key_down(Key.UP)) - float(inp.is_key_down(Key.DOWN)),
        )
        cam.position = cam.position + pan * (CAMERA_SPEED * dt / cam.zoom)
        zoom_input = float(inp.is_key_down(Key.E)) - float(inp.is_key_down(Key.Q))
        zoom_input += inp.mouse_wheel[1] * 0.5
        cam.zoom = min(8.0, max(0.15, cam.zoom * 2.0 ** (zoom_input * dt * 2)))

        move = Vec2(
            float(inp.is_key_down(Key.D)) - float(inp.is_key_down(Key.A)),
            float(inp.is_key_down(Key.W)) - float(inp.is_key_down(Key.S)),
        )
        self.player = self.player + move * (PLAYER_SPEED * dt)
        self.mouse_world = cam.screen_to_world(Vec2(*inp.mouse_position))

        self._title_timer += dt
        if self._title_timer >= 0.25:
            self._title_timer = 0.0
            self.window.title = (
                f"NEXUS graphics demo | {self.clock.fps:4.0f} FPS | zoom {cam.zoom:.2f} | "
                f"camera ({cam.position.x:.0f}, {cam.position.y:.0f}) | "
                f"mouse world ({self.mouse_world.x:.0f}, {self.mouse_world.y:.0f})"
            )

    # -- render --------------------------------------------------------------
    def on_render(self, renderer: Renderer, alpha: float) -> None:
        self._draw_grid(renderer)
        t = self.time

        # Ground: a filled rectangle.
        renderer.draw_rect(Transform(position=Vec2(0, -260)), 1400, 60, GROUND)

        # Rotating filled square with a counter-rotating outline around it.
        spin = Transform(position=Vec2(-250, 120), rotation=t)
        renderer.draw_rect(spin, 90, 90, ORANGE)
        renderer.draw_rect(
            spin.with_rotation(-t * 0.6), 140, 140, ORANGE, filled=False, line_width=2
        )

        # Circle orbiting a point, joined to the centre by a line.
        centre = Vec2(250, 120)
        orbit = centre + Vec2(math.cos(t * 1.5), math.sin(t * 1.5)) * 90
        renderer.draw_circle(Transform(position=centre), 90, TEAL, filled=False, line_width=1)
        renderer.draw_line(centre, orbit, TEAL, line_width=2)
        renderer.draw_circle(Transform(position=orbit), 22, TEAL)

        # Polygons: a star that pulses and spins, and a triangle placed with a parent-style
        # transform (scale + rotation + position all applied together).
        pulse = 1.0 + 0.25 * math.sin(t * 3)
        star_t = Transform(position=Vec2(0, 60), rotation=-t * 0.5, scale=Vec2(pulse, pulse))
        renderer.draw_polygon(STAR, GOLD, transform=star_t)
        renderer.draw_polygon(STAR, GOLD, transform=star_t.with_scale(pulse * 1.3), filled=False)
        tri_t = Transform(position=Vec2(0, -140), rotation=math.sin(t) * 0.5, scale=Vec2(1.6, 1.0))
        renderer.draw_polygon(TRIANGLE, PINK, transform=tri_t)

        # Player (controlled with WASD) and the mouse marker.
        renderer.draw_rect(Transform(position=self.player), 40, 40, PLAYER)
        renderer.draw_rect(
            Transform(position=self.player), 40, 40, Color(255, 255, 255), filled=False
        )
        renderer.draw_circle(Transform(position=self.mouse_world), 28, MOUSE)

    def _draw_grid(self, renderer: Renderer) -> None:
        bottom_left, top_right = renderer.camera.visible_world_bounds()
        left, bottom = bottom_left.x, bottom_left.y
        right, top = top_right.x, top_right.y
        x = math.floor(left / GRID_STEP) * GRID_STEP
        while x <= right:
            colour = AXIS if x == 0 else GRID
            renderer.draw_line(Vec2(x, bottom), Vec2(x, top), colour)
            x += GRID_STEP
        y = math.floor(bottom / GRID_STEP) * GRID_STEP
        while y <= top:
            colour = AXIS if y == 0 else GRID
            renderer.draw_line(Vec2(left, y), Vec2(right, y), colour)
            y += GRID_STEP


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--frames", type=int, default=None, help="exit after N frames")
    parser.add_argument("--headless", action="store_true", help="use the headless backend")
    args = parser.parse_args()

    configure_logging("INFO")
    config = AppConfig(
        title="NEXUS graphics demo",
        backend="headless" if args.headless else "pygame",
        clear_color=SKY,
    )
    GraphicsDemo(config).run(max_frames=args.frames)


if __name__ == "__main__":
    main()
