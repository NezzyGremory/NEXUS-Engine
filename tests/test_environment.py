"""Smoke tests: the stack the engine depends on is importable and usable."""

import sys

import pytest

import engine


def test_python_version():
    assert sys.version_info >= (3, 12)


def test_engine_package_version():
    assert engine.__version__ == "0.0.1"


@pytest.mark.integration
def test_pygame_ce_available():
    import pygame

    assert pygame.version.vernum >= (2, 5)
    assert "ce" in pygame.version.ver or hasattr(pygame, "IS_CE")


@pytest.mark.integration
def test_pymunk_simulates_gravity():
    import pymunk

    space = pymunk.Space()
    space.gravity = (0, -900)
    body = pymunk.Body(1, 1)
    body.position = (0, 100)
    space.add(body, pymunk.Circle(body, 5))
    for _ in range(60):
        space.step(1 / 60)
    assert body.position.y < 100


@pytest.mark.integration
def test_imgui_bundle_importable():
    from imgui_bundle import imgui

    assert hasattr(imgui, "create_context")
