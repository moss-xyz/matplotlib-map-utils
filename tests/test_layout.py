############################################################
# test_layout.py checks the sizes and positions of things,
# as numbers, without drawing anything
############################################################

import pathlib

import pyproj
import pytest

from matplotlib_map_utils.layout.inset_map import _connect_corners, _find_extent, _place_inset
from matplotlib_map_utils.layout.north_arrow import _find_north
from matplotlib_map_utils.layout.scale_bar import AxisSize, _layout_bar
from matplotlib_map_utils.validation import scale_bar as sbt

### SCALE BAR ###

# 10 inches is 500km, so 100km is 2 inches (144 points)
AXIS = AxisSize(width=10, height=5, xlim=(0, 500_000), ylim=(0, 250_000), dpi=100)


def layout_bar(style="boxes", bar=None, units=None, labels=None):
    text = {"fontsize": 10, "stroke_width": 1}
    bar = {"projection": 3857, "max": 100, "major_div": 2, "minor_div": 1, "height": 0.5, "minor_frac": 0.5} | (
        bar or {}
    )
    return _layout_bar(
        AXIS,
        style,
        sbt.ScaleBarBarModel(**bar).model_dump(),
        sbt.ScaleBarUnitsModel(**(text | (units or {}))).model_dump(),
        sbt.ScaleBarLabelsModel(**(text | (labels or {}))).model_dump(),
    )


def test_boxes():
    layout = layout_bar()
    assert (layout.max, layout.length, layout.height) == (100, 2, 36)
    assert layout.boxes == [72, 72]
    # The bar starts in the middle of the first label
    assert layout.spacer == layout.labels[0].x == 36
    assert layout.ticks == []


def test_boxes_with_minor_divisions():
    assert layout_bar(bar={"minor_div": 2, "minor_type": "all"}).boxes == [36] * 4
    first = layout_bar(bar={"minor_div": 2, "minor_type": "first"})
    assert first.boxes == [36, 36, 72]
    assert first.spacer == 18


@pytest.mark.parametrize(
    "loc, major, minor",
    [("above", (0, 0.5), (0, 0.25)), ("below", (-0.5, 0), (-0.25, 0)), ("middle", (-0.25, 0.25), (-0.125, 0.125))],
)
def test_ticks(loc, major, minor):
    layout = layout_bar("ticks", bar={"minor_div": 2, "minor_type": "all", "tick_loc": loc})
    assert layout.ticks == [(0, *major), (0.5, *minor), (1, *major), (1.5, *minor), (2, *major)]
    assert layout.boxes == []


# However the bar is divided, each label should be centered on its division
@pytest.mark.parametrize("minor_type", ["all", "first", "none"])
@pytest.mark.parametrize("major_div, minor_div", [(1, 1), (1, 3), (2, 2), (3, 1), (3, 4)])
def test_labels_line_up_with_the_ticks(minor_type, major_div, minor_div):
    bar = {"major_div": major_div, "minor_div": minor_div, "minor_type": minor_type}
    layout = layout_bar("ticks", bar=bar, units={"loc": "opposite"}, labels={"style": "minor_all"})
    centers, start = [], 0
    for label in layout.labels:
        if label.text is not None:
            centers.append(start + label.x)
        start += label.width
    assert centers == pytest.approx([layout.spacer + x * 72 for x, _, _ in layout.ticks])


def test_a_single_label_is_as_wide_as_the_bar():
    layout = layout_bar(bar={"major_div": 1}, labels={"style": "last_only"})
    assert layout.spacer is None
    assert layout.boxes == [144]
    assert [(t.width, t.x, t.ha) for t in layout.labels] == [(144, 72, "center")]


@pytest.mark.parametrize(
    "loc, reverse, expected",
    [
        ("bar", False, (72, 5, "left")),
        ("bar", True, (72, 67, "right")),
        ("opposite", False, (108, 72, "right")),
        ("opposite", True, (108, 36, "left")),
    ],
)
def test_units(loc, reverse, expected):
    layout = layout_bar(bar={"reverse": reverse}, units={"loc": loc})
    assert (layout.units.width, layout.units.x, layout.units.ha) == expected
    assert (layout.units.text, layout.units.height, layout.units.y) == ("km", 12, 6)
    assert [t.text for t in layout.labels] == ["0", "50", "100"]


def test_units_as_text_are_part_of_the_last_label():
    layout = layout_bar(units={"loc": "text", "label": "kms"})
    assert layout.units is None
    assert [t.text for t in layout.labels] == ["0", "50", "100 kms"]


def test_vertical_bars_use_the_height():
    # The height is half as long, for half of the distance, so it should be the same
    assert layout_bar(bar={"rotation": 90}) == layout_bar()


### NORTH ARROW ###


def test_north_is_up_in_web_mercator():
    assert _find_north(3857, (-10_000_000, 4_000_000)) == pytest.approx(0, abs=1e-6)


# In a conic projection north is up in the middle of it, and tilts towards the middle on either side
def test_north_tilts_away_from_the_middle():
    crs = pyproj.CRS(5070)
    assert _find_north(crs, (0, 1_500_000)) == pytest.approx(0, abs=1e-6)
    west, east = _find_north(crs, (-2_000_000, 1_500_000)), _find_north(crs, (2_000_000, 1_500_000))
    assert west < -10
    assert east == pytest.approx(-west)


### INSET MAP ###


# A 1x1 inch inset with 0.5 inches of padding, on a map that is 10 inches wide and 5 inches tall
@pytest.mark.parametrize(
    "location, x, y",
    [
        ("upper left", 0.05, 0.7),
        ("upper center", 0.45, 0.7),
        ("upper right", 0.85, 0.7),
        ("center left", 0.05, 0.4),
        ("center", 0.45, 0.4),
        ("center right", 0.85, 0.4),
        ("lower left", 0.05, 0.1),
        ("lower center", 0.45, 0.1),
        ("lower right", 0.85, 0.1),
    ],
)
def test_place_inset(location, x, y):
    assert _place_inset((10, 5), location, (1, 1), (0.5, 0.5)) == pytest.approx([x, y, 0.1, 0.2])


@pytest.mark.parametrize(
    "location, x, y",
    [
        ("upper left", 0.5, 0.3),
        ("center", 0.45, 0.4),
        ("center right", 0.4, 0.4),
        ("lower left", 0.5, 0.5),
        ("lower center", 0.45, 0.5),
    ],
)
def test_place_inset_with_coords(location, x, y):
    assert _place_inset((10, 5), location, (1, 1), (0.5, 0.5), (0.5, 0.5)) == pytest.approx([x, y, 0.1, 0.2])


def test_find_extent():
    # 10% of the shorter side is added to every side
    extent = _find_extent((0, 200), (0, 100), 3857, 3857, pad=0.1)
    assert extent.bounds == pytest.approx((-10, -10, 210, 110))
    # When it is tilted, the straightened version is the smallest box around it
    limits = (500_000, 900_000), (100_000, 500_000), 3520, 3857
    tilted, straight = _find_extent(*limits, straighten=False), _find_extent(*limits)
    assert straight.bounds == tilted.bounds
    assert straight.area > tilted.area


def test_connect_corners():
    def box(x, y):
        return [(x, y), (x, y + 1), (x + 1, y + 1), (x + 1, y)]

    # Next to each other, so the edges that face each other are connected
    assert _connect_corners(box(0, 0), box(3, 0)) == [[(1, 0), (3, 0)], [(1, 1), (3, 1)]]
    # Diagonal, so the outside corners are
    assert sorted(_connect_corners(box(0, 0), box(3, 3))) == [[(0, 1), (3, 4)], [(1, 0), (4, 3)]]
    # One is inside of the other, so nothing is
    inside = [(0.4, 0.4), (0.4, 0.6), (0.6, 0.6), (0.6, 0.4)]
    assert _connect_corners(inside, box(0, 0)) == []


### STRUCTURE ###


# The point of layout/ is that it can be used without drawing, so it shouldn't start to depend on matplotlib
def test_layout_does_not_draw():
    folder = pathlib.Path(__file__).parents[1] / "matplotlib_map_utils" / "layout"
    files = [*folder.glob("*.py")]
    assert files
    for file in files:
        assert "import matplotlib" not in file.read_text(encoding="utf-8"), f"{file.name} imports matplotlib"
