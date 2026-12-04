import pytest

from engine.graphics.color import BLACK, TRANSPARENT, WHITE, Color


def test_rgb_defaults_to_opaque():
    c = Color(10, 20, 30)
    assert c.rgba == (10, 20, 30, 255)
    assert c.rgb == (10, 20, 30)


def test_rgba():
    assert Color(1, 2, 3, 4).rgba == (1, 2, 3, 4)


@pytest.mark.parametrize(
    "bad", [(-1, 0, 0), (0, 256, 0), (0, 0, 999), (0, 0, 0, -5), (0, 0, 0, 256)]
)
def test_out_of_range_rejected(bad):
    with pytest.raises(ValueError):
        Color(*bad)


@pytest.mark.parametrize("bad", [(1.5, 0, 0), ("1", 0, 0), (True, 0, 0), (0, 0, None)])
def test_non_int_channels_rejected(bad):
    with pytest.raises(TypeError):
        Color(*bad)


def test_boundaries_accepted():
    assert Color(0, 0, 0, 0) == TRANSPARENT
    assert Color(255, 255, 255, 255) == WHITE


def test_from_floats_rounds_to_nearest():
    assert Color.from_floats(0.0, 0.5, 1.0) == Color(0, 128, 255, 255)
    assert Color.from_floats(1, 1, 1, 0).a == 0


@pytest.mark.parametrize("bad", [(-0.1, 0, 0), (0, 1.1, 0), (0, 0, 0, 2)])
def test_from_floats_range_checked(bad):
    with pytest.raises(ValueError):
        Color.from_floats(*bad)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("#ff8000", Color(255, 128, 0)),
        ("ff8000", Color(255, 128, 0)),
        ("#f80", Color(255, 136, 0)),
        ("#11223344", Color(0x11, 0x22, 0x33, 0x44)),
    ],
)
def test_from_hex(text, expected):
    assert Color.from_hex(text) == expected


@pytest.mark.parametrize("bad", ["", "#12", "#12345", "#gggggg", "#1234567"])
def test_from_hex_invalid(bad):
    with pytest.raises(ValueError):
        Color.from_hex(bad)


def test_hex_round_trip():
    for c in (Color(1, 2, 3), Color(255, 0, 128, 7)):
        assert Color.from_hex(c.to_hex()) == c
    assert Color(1, 2, 3).to_hex() == "#010203"


def test_with_alpha_and_immutability():
    c = Color(1, 2, 3)
    assert c.with_alpha(9) == Color(1, 2, 3, 9)
    with pytest.raises(AttributeError):
        c.r = 5  # type: ignore[misc]


def test_lerp():
    assert BLACK.lerp(WHITE, 0.5) == Color(128, 128, 128)
    assert BLACK.lerp(WHITE, 0) == BLACK
    assert BLACK.lerp(WHITE, 1) == WHITE
    assert BLACK.lerp(WHITE, 5) == WHITE  # clamped
    assert BLACK.lerp(WHITE, -5) == BLACK


def test_hashable():
    assert len({Color(1, 2, 3), Color(1, 2, 3), Color(3, 2, 1)}) == 2
