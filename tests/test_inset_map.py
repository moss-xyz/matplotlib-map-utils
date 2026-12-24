import numpy
import pytest
import shapely

from matplotlib_map_utils import (
    DetailIndicator,
    ExtentIndicator,
    InsetMap,
    indicate_detail,
    indicate_extent,
    inset_map,
    inset_usa,
)

# A square map: 1,000km x 1,000km, and 4.8in x 4.8in
SQUARE = {"xlim": (0, 1_000_000), "ylim": (0, 1_000_000), "figsize": (5, 5)}


# Creates a map with a 1in inset, that is zoomed in to a 100km box centered on zoom
# Both center and zoom are fractions of the parent map
def map_with_inset(new_map, center, zoom):
    fig, ax = new_map(**SQUARE)
    iax = inset_map(ax, location="center", coords=center, imsize=1, xticks=[], yticks=[])
    x, y = zoom[0] * 1_000_000, zoom[1] * 1_000_000
    iax.set(xlim=(x - 50_000, x + 50_000), ylim=(y - 50_000, y + 50_000))
    return fig, ax, iax


### IMAGES ###


def test_image_inset(new_map, check_image):
    fig, ax = new_map(figsize=(3, 3))
    inset_map(ax, location="lower left", imsize=1, pad=0.1, xticks=[], yticks=[])
    inset_map(ax, location="upper right", imsize=(1.5, 0.75), pad=(0.2, 0.4), xticks=[], yticks=[])
    check_image(fig, "inset_map")


def test_image_extent(new_map, check_image):
    fig, ax, iax = map_with_inset(new_map, center=(0.8, 0.2), zoom=(0.4, 0.6))
    indicate_extent(ax, iax, 3857, 3857)
    check_image(fig, "indicate_extent")


@pytest.mark.parametrize(
    "name, center, zoom",
    [
        ("diagonal", (0.2, 0.2), (0.7, 0.7)),
        ("beside", (0.2, 0.5), (0.7, 0.5)),
    ],
)
def test_image_detail(new_map, check_image, name, center, zoom):
    fig, ax, iax = map_with_inset(new_map, center, zoom)
    indicate_detail(ax, iax, 3857, 3857)
    check_image(fig, f"indicate_detail_{name}")


### PLACEMENT ###


# Returns the left, bottom, width, and height of the inset, in inches from the corner of the parent
def inches(fig, ax, iax):
    fig.canvas.draw()
    parent, inset = ax.get_window_extent(), iax.get_window_extent()
    return [v / fig.dpi for v in (inset.x0 - parent.x0, inset.y0 - parent.y0, inset.width, inset.height)]


@pytest.mark.parametrize(
    "location, left, bottom",
    [
        ("lower left", 0.1, 0.1),
        ("lower right", 3.7, 0.1),
        ("upper left", 0.1, 3.7),
        ("upper right", 3.7, 3.7),
        # pad is the space to the edge of the map, so it isn't used in a direction that the inset is centered in
        ("center left", 0.1, 1.9),
        ("center right", 3.7, 1.9),
        ("lower center", 1.9, 0.1),
        ("upper center", 1.9, 3.7),
        ("center", 1.9, 1.9),
    ],
)
def test_location_size_and_pad(new_map, location, left, bottom):
    fig, ax = new_map(**SQUARE)
    iax = inset_map(ax, location=location, imsize=1, pad=0.1)
    assert inches(fig, ax, iax) == pytest.approx([left, bottom, 1, 1])


# The middle of the map is 2.4 inches from each side
@pytest.mark.parametrize("vertical, bottom", [("lower", 2.4), ("center", 1.9), ("upper", 1.4)])
@pytest.mark.parametrize("horizontal, left", [("left", 2.4), ("center", 1.9), ("right", 1.4)])
def test_coords_place_the_inset_by_its_location(new_map, vertical, bottom, horizontal, left):
    location = "center" if vertical == horizontal else f"{vertical} {horizontal}"
    fig, ax = new_map(**SQUARE)
    iax = inset_map(ax, location=location, imsize=1, coords=(0.5, 0.5))
    assert inches(fig, ax, iax) == pytest.approx([left, bottom, 1, 1])


def test_coords_can_use_the_units_of_the_map(new_map):
    fig, ax = new_map(**SQUARE)
    in_data = inset_map(ax, location="lower left", imsize=1, coords=(250_000, 500_000), transform=ax.transData)
    in_axis = inset_map(ax, location="lower left", imsize=1, coords=(0.25, 0.5), transform=ax.transAxes)
    assert inches(fig, ax, in_data) == pytest.approx([1.2, 2.4, 1, 1])
    assert inches(fig, ax, in_axis) == pytest.approx([1.2, 2.4, 1, 1])


def test_class_matches_function(new_map):
    fig, ax = new_map(**SQUARE)
    from_function = inset_map(ax, location="upper left", imsize=(1, 2), pad=0.3)
    from_class = InsetMap(location="upper left", imsize=(1, 2), pad=0.3, to_plot=[]).create(ax)
    assert inches(fig, ax, from_class) == pytest.approx(inches(fig, ax, from_function))


def test_class_without_to_plot(new_map):
    _, ax = new_map(**SQUARE)
    assert InsetMap(imsize=1).create(ax) in ax.child_axes


# see https://github.com/moss-xyz/matplotlib-map-utils/issues/24
@pytest.mark.parametrize("shown", ["alaska", "hawaii", "dc", "puerto_rico"])
def test_inset_usa_one_at_a_time(new_map, shown):
    _, ax = new_map(**SQUARE)
    options = dict.fromkeys(["alaska", "hawaii", "dc", "puerto_rico"], False) | {shown: True}
    assert len(inset_usa(ax, imsize=1, **options)) == 1


def test_inset_usa_all_without_overlaps(new_map):
    fig, ax = new_map(**SQUARE)
    insets = inset_usa(ax, imsize=1, pad=0.1)
    assert len(insets) == 4
    boxes = [shapely.box(l, b, l + w, b + h) for l, b, w, h in (inches(fig, ax, i) for i in insets)]
    assert shapely.union_all(boxes).area == pytest.approx(sum(b.area for b in boxes))


### INDICATORS ###


def test_extent_covers_the_inset(new_map):
    _, ax, iax = map_with_inset(new_map, center=(0.8, 0.2), zoom=(0.4, 0.6))
    shape = indicate_extent(ax, iax, 3857, 3857, pad=0, plot=False, to_return="shape")
    assert shape.bounds == pytest.approx((350_000, 550_000, 450_000, 650_000))


def test_extent_pad(new_map):
    _, ax, iax = map_with_inset(new_map, center=(0.8, 0.2), zoom=(0.4, 0.6))
    shape = indicate_extent(ax, iax, 3857, 3857, pad=0.1, plot=False, to_return="shape")
    assert shape.bounds == pytest.approx((340_000, 540_000, 460_000, 660_000))


# pad is a fraction of the shorter side, and is the same on every side
@pytest.mark.parametrize("width, height", [(200_000, 100_000), (100_000, 200_000)])
def test_extent_pad_when_not_square(new_map, width, height):
    _, ax, iax = map_with_inset(new_map, center=(0.8, 0.2), zoom=(0.4, 0.6))
    iax.set(xlim=(300_000, 300_000 + width), ylim=(400_000, 400_000 + height))
    shape = indicate_extent(ax, iax, 3857, 3857, pad=0.1, straighten=False, plot=False, to_return="shape")
    expected = shapely.box(290_000, 390_000, 310_000 + width, 410_000 + height)
    assert shape.symmetric_difference(expected).area == pytest.approx(0, abs=1)


def test_extent_converts_between_crs(new_map):
    _, ax, iax = map_with_inset(new_map, center=(0.8, 0.2), zoom=(0.4, 0.6))
    iax.set(xlim=(1, 2), ylim=(3, 4))  # degrees
    shape = indicate_extent(ax, iax, 3857, 4326, pad=0, plot=False, to_return="shape")
    assert shape.bounds == pytest.approx((111_319, 334_111, 222_639, 445_640), abs=1)


# The extent covers 0.35 to 0.45 of the map across, and 0.55 to 0.65 up
def test_extent_returns_axis_and_figure_corners(new_map):
    fig, ax, iax = map_with_inset(new_map, center=(0.8, 0.2), zoom=(0.4, 0.6))
    corners = numpy.array(indicate_extent(ax, iax, 3857, 3857, pad=0, to_return="ax"))
    assert [*corners.min(axis=0), *corners.max(axis=0)] == pytest.approx([0.35, 0.55, 0.45, 0.65])
    # The map covers 96% of the figure, with 2% on each side
    in_figure = numpy.array(indicate_extent(ax, iax, 3857, 3857, pad=0, to_return="fig"))
    assert in_figure == pytest.approx(corners * 0.96 + 0.02)


# see https://github.com/moss-xyz/matplotlib-map-utils/issues/43
@pytest.mark.parametrize("plot", [True, False])
def test_extent_returns_patch(new_map, plot):
    _, ax, iax = map_with_inset(new_map, center=(0.8, 0.2), zoom=(0.4, 0.6))
    patch = indicate_extent(ax, iax, 3857, 3857, pad=0, plot=plot, to_return="patch")
    assert patch.get_xy().min(axis=0) == pytest.approx((350_000, 550_000))
    assert (patch in ax.get_children()) == plot


def test_detail_connectors_and_lines_are_the_same(new_map):
    _, ax, iax = map_with_inset(new_map, center=(0.2, 0.2), zoom=(0.7, 0.7))
    connectors, lines = (indicate_detail(ax, iax, 3857, 3857, to_return=r) for r in ("connectors", "lines"))
    assert numpy.allclose(connectors, lines)


def test_extent_indicator_class(new_map):
    _, ax, iax = map_with_inset(new_map, center=(0.8, 0.2), zoom=(0.4, 0.6))
    from_class = ExtentIndicator(to_return="shape", pad=0).create(ax, iax, 3857, 3857)
    assert from_class.equals(indicate_extent(ax, iax, 3857, 3857, pad=0, to_return="shape"))


# Wherever the inset is, the lines connecting it to its extent shouldn't cut through either box
@pytest.mark.parametrize(
    "center, zoom",
    [
        pytest.param((0.2, 0.2), (0.7, 0.7), id="extent_upper_right"),
        pytest.param((0.8, 0.2), (0.3, 0.7), id="extent_upper_left"),
        pytest.param((0.2, 0.8), (0.7, 0.3), id="extent_lower_right"),
        pytest.param((0.8, 0.8), (0.3, 0.3), id="extent_lower_left"),
        pytest.param((0.2, 0.5), (0.7, 0.5), id="extent_right"),
        pytest.param((0.8, 0.5), (0.3, 0.5), id="extent_left"),
        pytest.param((0.5, 0.2), (0.5, 0.7), id="extent_above"),
        pytest.param((0.5, 0.8), (0.5, 0.3), id="extent_below"),
        pytest.param((0.8, 0.8), (0.3, 0.6), id="extent_left_and_slightly_below"),
        pytest.param((0.8, 0.8), (0.3, 0.7), id="extent_left_and_partly_beside"),
        pytest.param((0.2, 0.2), (0.7, 0.2 + 0.5 / 4.8 - 0.05), id="tops_line_up"),
    ],
)
def test_detail_lines_avoid_the_boxes(new_map, center, zoom):
    _, ax, iax = map_with_inset(new_map, center, zoom)
    lines = indicate_detail(ax, iax, 3857, 3857, pad=0, to_return="lines")
    half = 0.5 / 4.8  # the inset is 1in wide, on a 4.8in map
    boxes = [
        shapely.box(center[0] - half, center[1] - half, center[0] + half, center[1] + half),
        shapely.box(zoom[0] - 0.05, zoom[1] - 0.05, zoom[0] + 0.05, zoom[1] + 0.05),
    ]
    assert len(lines) == 2
    for line in lines:
        line = shapely.LineString(numpy.array(line))
        for box in boxes:
            assert line.distance(box) == pytest.approx(0, abs=1e-6)  # the line has to reach the box...
            assert line.intersection(box.buffer(-1e-6)).is_empty  # ...without going inside of it


# Without straighten, the corners of the extent are returned in a different order
def test_detail_lines_do_not_depend_on_straighten(new_map):
    _, ax, iax = map_with_inset(new_map, center=(0.8, 0.8), zoom=(0.3, 0.3))
    lines = [
        numpy.array(sorted(numpy.array(indicate_detail(ax, iax, 3857, 3857, straighten=s, to_return="lines")).tolist()))
        for s in (True, False)
    ]
    assert lines[0] == pytest.approx(lines[1])


# There is no good way to connect boxes when one is inside of the other
def test_detail_has_no_lines_when_the_extent_is_inside_the_inset(new_map):
    _, ax, iax = map_with_inset(new_map, center=(0.5, 0.5), zoom=(0.5, 0.5))
    assert indicate_detail(ax, iax, 3857, 3857, pad=0, to_return="lines") == []
    assert len(ax.lines) == 0


# If they only partly overlap, the lines still go around the outside
def test_detail_lines_when_the_boxes_partly_overlap(new_map):
    _, ax, iax = map_with_inset(new_map, center=(0.5, 0.5), zoom=(0.6, 0.6))
    lines = indicate_detail(ax, iax, 3857, 3857, pad=0, to_return="lines")
    half = 0.5 / 4.8
    expected = [[(0.55, 0.65), (0.5 - half, 0.5 + half)], [(0.65, 0.55), (0.5 + half, 0.5 - half)]]
    assert numpy.array(sorted(numpy.array(lines).tolist())) == pytest.approx(numpy.array(expected))


# see https://github.com/moss-xyz/matplotlib-map-utils/issues/39
@pytest.mark.parametrize(
    "options",
    [
        {},
        {"linecolor": "red", "linewidth": 3},
    ],
)
def test_detail_indicator_class_matches_function(new_map, pixels, options):
    fig_func, ax, iax = map_with_inset(new_map, center=(0.2, 0.2), zoom=(0.7, 0.7))
    indicate_detail(ax, iax, 3857, 3857, **options)
    fig_class, ax, iax = map_with_inset(new_map, center=(0.2, 0.2), zoom=(0.7, 0.7))
    DetailIndicator(**options).create(ax, iax, 3857, 3857)
    assert numpy.array_equal(pixels(fig_func), pixels(fig_class))


# This is on purpose: the indicator looks best when all of its lines match, so they can't be styled separately
@pytest.mark.parametrize(
    "options, color, width",
    [
        ({}, "black", 1),
        ({"linecolor": "red", "linewidth": 3}, "red", 3),
    ],
)
def test_connectors_match_the_box(new_map, options, color, width):
    _, ax, iax = map_with_inset(new_map, center=(0.2, 0.2), zoom=(0.7, 0.7))
    indicate_detail(ax, iax, 3857, 3857, **options)
    assert [(line.get_color(), line.get_linewidth()) for line in ax.lines] == [(color, width)] * 2


# The inset covers the ends of the lines, which cover the box around the extent
def test_detail_drawing_order(new_map):
    _, ax, iax = map_with_inset(new_map, center=(0.2, 0.2), zoom=(0.7, 0.7))
    indicate_detail(ax, iax, 3857, 3857, zorder=10)
    box = ax.patches[0]
    assert (box.get_zorder(), *[line.get_zorder() for line in ax.lines], iax.get_zorder()) == (10, 11, 11, 12)


# Where the lines should go from and to: the corners of the extent and the inset, in pixels
def line_ends(ax, iax, extent):
    box = extent.get_xy()
    corners = {
        "extent": ax.transData.transform(box[:4]),
        "inset": iax.transAxes.transform([(0, 0), (0, 1), (1, 1), (1, 0)]),
    }
    ends = {"extent": [], "inset": []}
    for line in ax.lines:
        points = line.get_transform().transform(line.get_xydata())
        for end, point in zip(ends, points):
            distances = numpy.hypot(*(corners[end] - point).T)
            assert distances.min() < 0.01, f"the line doesn't reach the {end}"
            ends[end].append(int(distances.argmin()))
    return ends


# see https://github.com/moss-xyz/matplotlib-map-utils/issues/32
def test_detail_lines_reach_an_inset_outside_the_map(new_map, pixels):
    fig, ax = new_map(**SQUARE)
    ax.set_position([0.05, 0.25, 0.5, 0.5])
    iax = inset_map(ax, location="center left", coords=(1.4, 0.5), imsize=1, xticks=[], yticks=[])
    iax.set(xlim=(400_000, 500_000), ylim=(400_000, 500_000))
    indicate_detail(ax, iax, 3857, 3857, linecolor="red")
    assert len(ax.lines) == 2
    line_ends(ax, iax, ax.patches[0])
    # The gap between the map and the inset is 20% of the figure, so look in the middle of it
    image = pixels(fig).astype(int)
    gap = image[:, int(image.shape[1] * 0.65)]
    red = (gap[:, 0] > 200) & (gap[:, 1] < 150)
    # Two separate lines, instead of one or none
    assert numpy.count_nonzero(numpy.diff(red.astype(int)) == 1) == 2


@pytest.mark.parametrize("change", ["resize", "tight_layout", "limits", "move"])
def test_detail_lines_stay_connected(new_map, change):
    fig, ax = new_map(figsize=(6, 3), xlim=(0, 1_000_000), ylim=(0, 600_000))
    ax.set_position([0.05, 0.1, 0.5, 0.8])
    ax.set_aspect("equal")
    # Not using inset_map(), as this has a position (and aspect) that doesn't depend on the map
    iax = fig.add_axes([0.65, 0.3, 0.3, 0.5], xticks=[], yticks=[], xlim=(2e5, 3e5), ylim=(1e5, 2e5), aspect="equal")
    indicate_detail(ax, iax, 3857, 3857)
    before = line_ends(ax, iax, ax.patches[0])
    positions = [line.get_xydata() for line in ax.lines]
    if change == "resize":
        fig.set_size_inches(4, 5)
    elif change == "tight_layout":
        ax.set_position([0.05, 0.1, 0.5, 0.6])
        ax.set_ylabel("A label\nthat is long", fontsize=20)
        fig.tight_layout()
    elif change == "limits":
        ax.set(xlim=(-200_000, 800_000), ylim=(-100_000, 500_000))
    else:
        # To the other side of the extent, so different corners have to be connected
        ax.set_position([0.5, 0.1, 0.45, 0.8])
        iax.set_position([0.05, 0.3, 0.3, 0.5])
    fig.canvas.draw()
    after = line_ends(ax, iax, ax.patches[0])
    assert not numpy.allclose(positions, [line.get_xydata() for line in ax.lines])
    assert (before == after) == (change != "move")


# The lines reach outside of the map, but shouldn't be counted as part of its size
def test_detail_lines_do_not_shrink_the_map(new_map):
    fig, ax = new_map(figsize=(6, 3))
    iax = fig.add_axes([0.7, 0.3, 0.2, 0.4], xticks=[], yticks=[], xlim=(2e5, 3e5), ylim=(1e5, 2e5))
    ax.set_position([0.05, 0.1, 0.5, 0.8])
    before = ax.get_tightbbox().bounds
    indicate_detail(ax, iax, 3857, 3857)
    assert ax.get_tightbbox().bounds == pytest.approx(before)


# Changing a line while it is being drawn asks for another drawing, so only do so if it has moved
def test_detail_lines_only_change_when_they_move(new_map, monkeypatch):
    fig, ax, iax = map_with_inset(new_map, center=(0.2, 0.2), zoom=(0.7, 0.7))
    indicate_detail(ax, iax, 3857, 3857)
    fig.canvas.draw()
    changes = []
    for line in ax.lines:
        monkeypatch.setattr(line, "set_data", lambda *args: changes.append(args))
    fig.canvas.draw()
    assert changes == []
    ax.set_xlim(-100_000, 900_000)
    fig.canvas.draw()
    assert len(changes) == 2


# Working out the layout of a figure is slow, so once is enough
@pytest.mark.parametrize("function", [indicate_extent, indicate_detail])
def test_indicators_only_need_one_layout(new_map, monkeypatch, function):
    fig, ax, iax = map_with_inset(new_map, center=(0.2, 0.2), zoom=(0.7, 0.7))
    calls = []
    original = fig.draw_without_rendering
    monkeypatch.setattr(fig, "draw_without_rendering", lambda: (calls.append(1), original()))
    function(ax, iax, 3857, 3857)
    assert len(calls) == 1
