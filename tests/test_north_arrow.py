import math

import matplotlib.patches
import numpy
import pyproj
import pytest

from matplotlib_map_utils import NorthArrow, north_arrow

# A spot in Alabama/Mississippi, to the west of the area EPSG:3520 (Georgia West) is meant for
# It is chosen because grid north and true north are visibly different there
AWAY = {"xlim": (0, 400_000), "ylim": (200_000, 600_000), "figsize": (3, 3)}

### IMAGES ###

@pytest.mark.parametrize("name, kwargs", [
    ("default", {}),
    ("size_xs", {"size": "xs"}),
    ("size_lg", {"size": "lg"}),
    ("scale", {"scale": 0.25}),
    ("rotated", {"rotation": {"degrees": 35}}),
    ("no_fancy", {"fancy": False}),
    ("no_shadow", {"shadow": False}),
    ("no_label", {"label": False}),
    ("label_left", {"label": {"position": "left", "text": "North", "fontsize": 12}}),
    ("colors", {"base": {"facecolor": "yellow", "edgecolor": "red", "linewidth": 3}, "fancy": {"facecolor": "blue"}}),
    ("aob", {"location": "lower left", "aob": {"facecolor": "white", "edgecolor": "black", "pad": 1}}),
])
def test_image(new_map, check_image, name, kwargs):
    fig, ax = new_map(figsize=(2.5, 2.5))
    north_arrow(ax, **({"location": "center"} | kwargs))
    check_image(fig, f"north_arrow_{name}")

### ROTATION ###

# Returns the angle that the arrow was actually drawn at, in degrees counter-clockwise from straight up
# Reading it as it is drawn (instead of from our own functions) means this doesn't depend on how the arrow is built
@pytest.fixture
def drawn_angle(monkeypatch):
    angles = []
    original = matplotlib.patches.Polygon.draw
    def _draw(self, renderer):
        matrix = self.get_transform().get_matrix()
        angles.append(math.degrees(math.atan2(matrix[1, 0], matrix[0, 0])))
        return original(self, renderer)
    monkeypatch.setattr(matplotlib.patches.Polygon, "draw", _draw)
    def _drawn_angle(fig):
        angles.clear()
        fig.canvas.draw()
        assert angles, "No arrow was drawn"
        assert angles == pytest.approx([angles[0]] * len(angles)) # base and fancy have to agree
        return angles[0]
    return _drawn_angle

# The angle from grid north to true north, according to pyproj
def true_north(crs, x, y):
    crs = pyproj.CRS(crs)
    lng, lat = pyproj.Transformer.from_crs(crs, crs.geodetic_crs, always_xy=True).transform(x, y)
    return pyproj.Proj(crs).get_factors(lng, lat).meridian_convergence

def add_with_function(ax, rotation):
    north_arrow(ax, rotation=rotation)

def add_with_class(ax, rotation):
    ax.add_artist(NorthArrow(rotation=rotation))

def add_with_property(ax, rotation):
    arrow = NorthArrow(rotation={"degrees": 10})
    arrow.rotation = rotation
    ax.add_artist(arrow)

METHODS = [add_with_function, add_with_class, add_with_property]

# From v4.1.0 to v4.1.2 all of these pointed straight up
@pytest.mark.parametrize("add", METHODS)
@pytest.mark.parametrize("rotation, point", [
    ({"crs": 3520, "reference": "center"}, (200_000, 400_000)),
    ({"crs": 3520, "reference": "center", "degrees": None}, (200_000, 400_000)),
    ({"crs": pyproj.CRS(3520), "reference": "center"}, (200_000, 400_000)),
    ({"crs": 3520, "reference": "axis", "coords": (0.1, 0.9)}, (40_000, 560_000)),
    ({"crs": 3520, "reference": "data", "coords": (100_000, 300_000)}, (100_000, 300_000)),
])
def test_points_to_true_north(new_map, drawn_angle, add, rotation, point):
    fig, ax = new_map(**AWAY)
    add(ax, dict(rotation))
    expected = true_north(3520, *point)
    assert abs(expected) > 1 # otherwise, an arrow pointing straight up would pass
    assert drawn_angle(fig) == pytest.approx(expected, abs=0.01)

@pytest.mark.parametrize("add", METHODS)
@pytest.mark.parametrize("rotation, expected", [({"degrees": 35}, 35), ({"degrees": -90}, -90), ({"degrees": 0}, 0), ({}, 0)])
def test_manual_rotation(new_map, drawn_angle, add, rotation, expected):
    fig, ax = new_map(**AWAY)
    add(ax, rotation)
    assert drawn_angle(fig) == pytest.approx(expected)

@pytest.mark.parametrize("add", METHODS)
def test_degrees_override_the_crs(new_map, drawn_angle, add):
    fig, ax = new_map(**AWAY)
    with pytest.warns(UserWarning, match="will be ignored"):
        add(ax, {"degrees": 35, "crs": 3520, "reference": "center"})
        angle = drawn_angle(fig)
    assert angle == pytest.approx(35)

@pytest.mark.parametrize("rotation", [
    {"crs": 3520},
    {"reference": "center"},
    {"crs": 3520, "reference": "axis"},
    {"degrees": None},
])
def test_incomplete_rotation_fails(rotation):
    with pytest.raises(ValueError, match="If degrees is None"):
        NorthArrow(rotation=rotation)

### DRAWING ###

@pytest.mark.parametrize("size", ["xs", "sm", "md", "lg", "xl"])
def test_function_and_class_match(new_map, pixels, size):
    fig_func, ax = new_map()
    north_arrow(ax, size=size)
    fig_class, ax = new_map()
    ax.add_artist(NorthArrow(size=size))
    assert numpy.array_equal(pixels(fig_func), pixels(fig_class))

# These aren't visible, so they can't be hidden: False warns, and means the same as None
# see https://github.com/moss-xyz/matplotlib-map-utils/issues/35
@pytest.mark.parametrize("component", ["pack", "aob", "rotation"])
def test_false_uses_the_defaults(new_map, pixels, component):
    fig_default, ax = new_map()
    north_arrow(ax)
    fig_false, ax = new_map()
    with pytest.warns(UserWarning, match=f"{component} can't be turned off"):
        north_arrow(ax, **{component: False})
    fig_property, ax = new_map()
    arrow = NorthArrow()
    with pytest.warns(UserWarning, match=f"{component} can't be turned off"):
        setattr(arrow, component, False)
    ax.add_artist(arrow)
    assert numpy.array_equal(pixels(fig_default), pixels(fig_false))
    assert numpy.array_equal(pixels(fig_default), pixels(fig_property))

def test_drawing_twice_is_stable(new_map, pixels):
    fig, ax = new_map(**AWAY)
    north_arrow(ax, rotation={"crs": 3520, "reference": "center"})
    assert numpy.array_equal(pixels(fig), pixels(fig))

### PART ZORDER ###

@pytest.fixture
def drawn_parts(monkeypatch):
    """Records (part_name, bbox) in the exact order leaf artists are painted."""
    calls = []
    orig_poly = matplotlib.patches.Polygon.draw
    orig_text = matplotlib.text.Text.draw

    def _poly(self, renderer):
        calls.append(("base" if self.get_path_effects() else "fancy", self.get_window_extent(renderer).bounds))
        return orig_poly(self, renderer)

    def _text(self, renderer):
        if self.get_text():
            calls.append(("label", self.get_window_extent(renderer).bounds))
        return orig_text(self, renderer)

    monkeypatch.setattr(matplotlib.patches.Polygon, "draw", _poly)
    monkeypatch.setattr(matplotlib.text.Text, "draw", _text)

    def _run(fig):
        calls.clear()
        fig.canvas.draw()
        return list(calls)

    return _run

@pytest.mark.parametrize("zorders, expected", [
    ({}, ["base", "fancy", "label"]),
    ({"base": 10, "fancy": 10, "label": 10}, ["base", "fancy", "label"]),
    ({"base": 200, "fancy": 99, "label": 99}, ["fancy", "label", "base"]),
    ({"base": 98, "fancy": -1, "label": 99}, ["fancy", "base", "label"]),
    ({"base": 98, "fancy": 99, "label": -1}, ["label", "base", "fancy"]),
    ({"base": 10, "label": 20, "fancy": 30}, ["base", "label", "fancy"]),
    ({"base": 30, "fancy": 20, "label": 10}, ["label", "fancy", "base"]),
])
def test_part_zorder_controls_draw_order(new_map, drawn_parts, zorders, expected):
    kwargs = {part: {"zorder": z} for part, z in zorders.items()}
    fig, ax = new_map(figsize=(2.5, 2.5))
    north_arrow(ax, location="center", **kwargs)
    assert [name for name, _ in drawn_parts(fig)] == expected

@pytest.mark.parametrize("position", ["top", "bottom", "left", "right"])
def test_part_zorder_preserves_label_layout(new_map, drawn_parts, position):
    fig_default, ax = new_map(figsize=(2.5, 2.5))
    north_arrow(ax, location="center", label={"position": position, "zorder": 99})
    default_boxes = dict(drawn_parts(fig_default))

    fig_behind, ax = new_map(figsize=(2.5, 2.5))
    north_arrow(ax, location="center", label={"position": position, "zorder": -1})
    behind_parts = drawn_parts(fig_behind)

    assert behind_parts[0][0] == "label"
    for part, bounds in behind_parts:
        assert bounds == pytest.approx(default_boxes[part])

def test_part_zorder_without_label_or_with_base_hidden(new_map, drawn_parts):
    fig_no_label, ax = new_map(figsize=(2.5, 2.5))
    north_arrow(ax, location="center", label=False, base={"zorder": 10}, fancy={"zorder": 5})
    assert [name for name, _ in drawn_parts(fig_no_label)] == ["fancy", "base"]

    fig_no_base, ax = new_map(figsize=(2.5, 2.5))
    north_arrow(ax, location="center", base=False, fancy={"zorder": 20}, label={"zorder": 10})
    assert [name for name, _ in drawn_parts(fig_no_base)] == ["label", "fancy"]

def test_part_zorder_works_with_class_setter_and_rotation(new_map, drawn_parts):
    fig, ax = new_map(**AWAY)
    arrow = NorthArrow(location="center", rotation={"degrees": 35})
    arrow.base = {"zorder": 200}
    arrow.label = {"zorder": 10}
    arrow.fancy = {"zorder": 50}
    ax.add_artist(arrow)
    assert [name for name, _ in drawn_parts(fig)] == ["label", "fancy", "base"]

def test_label_behind_base_pixel_order_is_distinct(new_map, pixels):
    # Verify actual rasterized pixels, not just draw() call order.
    fig_front, ax = new_map(figsize=(2.5, 2.5))
    north_arrow(ax, location="center", base={"facecolor": "white", "edgecolor": "black", "zorder": 10},
                fancy={"zorder": 20}, label={"stroke_width": 40, "stroke_color": "red", "zorder": 30})
    fig_back, ax = new_map(figsize=(2.5, 2.5))
    north_arrow(ax, location="center", base={"facecolor": "white", "edgecolor": "black", "zorder": 10},
                fancy={"zorder": 20}, label={"stroke_width": 40, "stroke_color": "red", "zorder": -1})
    assert not numpy.array_equal(pixels(fig_front), pixels(fig_back))
