"""Dependency-boundary and circular-import checks (static + fresh-interpreter)."""

import ast
import pkgutil
import subprocess
import sys
from pathlib import Path

import pytest

import engine

ENGINE_DIR = Path(engine.__file__).parent
ROOT = ENGINE_DIR.parent

# The only engine modules allowed to import pygame directly.
PYGAME_ALLOWED = {
    "engine/platform/pygame_backend.py",
    "engine/graphics/pygame_renderer.py",
}


def _modules() -> list[str]:
    return sorted(
        m.name for m in pkgutil.walk_packages(engine.__path__, prefix="engine.") if m.name
    )


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
    return found


def _module_path(name: str) -> Path:
    return ROOT / (name.replace(".", "/") + ".py")


def test_only_backend_modules_import_pygame():
    offenders = []
    for path in ENGINE_DIR.rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        top_level = {i.split(".")[0] for i in _imports(path)}
        if "pygame" in top_level and rel not in PYGAME_ALLOWED:
            offenders.append(rel)
    assert offenders == []


def test_allowed_pygame_modules_exist():
    for rel in PYGAME_ALLOWED:
        assert (ROOT / rel).exists(), rel


def test_engine_never_imports_editor():
    for path in ENGINE_DIR.rglob("*.py"):
        assert not any(i.split(".")[0] == "editor" for i in _imports(path)), path


def test_graphics_core_does_not_depend_on_backend_modules():
    """Everything in engine.graphics except the pygame renderer (and the lazy factory)
    must not import the pygame backend modules."""
    forbidden = {"engine.graphics.pygame_renderer", "engine.platform.pygame_backend"}
    for path in (ENGINE_DIR / "graphics").glob("*.py"):
        if path.name in {"pygame_renderer.py"}:
            continue
        # The factory may reference the backend only inside functions (lazy import).
        tree = ast.parse(path.read_text(encoding="utf-8"))
        module_level = {
            n.module for n in tree.body if isinstance(n, ast.ImportFrom) and n.module
        } | {a.name for n in tree.body if isinstance(n, ast.Import) for a in n.names}
        assert not (module_level & forbidden), (path.name, module_level & forbidden)


def test_graphics_layers_do_not_import_core_application():
    for path in (ENGINE_DIR / "graphics").glob("*.py"):
        assert "engine.core.application" not in _imports(path), path


@pytest.mark.parametrize("module", _modules())
def test_module_imports_cleanly_in_fresh_interpreter(module):
    """Importing any single module first must work (catches circular imports)."""
    result = subprocess.run(
        [sys.executable, "-I", "-c", f"import {module}"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
        env={"SDL_VIDEODRIVER": "dummy", "PYGAME_HIDE_SUPPORT_PROMPT": "1", **_base_env()},
    )
    assert result.returncode == 0, result.stderr


def _base_env() -> dict[str, str]:
    import os

    return {k: v for k, v in os.environ.items() if k in {"SYSTEMROOT", "PATH", "TEMP", "TMP"}}


def test_headless_stack_never_loads_pygame():
    """Running a full headless Application must not import pygame at all."""
    script = (
        "import sys\n"
        "from engine.core.application import Application\n"
        "from engine.core.settings import AppConfig\n"
        "import engine.graphics\n"
        "app = Application(AppConfig(backend='headless', target_fps=0))\n"
        "app.run(max_frames=3)\n"
        "assert 'pygame' not in sys.modules, 'pygame was imported'\n"
        "print('ok')\n"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", script],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
        env=_base_env(),
    )
    assert result.returncode == 0, result.stderr
    assert "ok" in result.stdout
