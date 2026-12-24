import fractions
import io

import matplotlib.offsetbox
import matplotlib.pyplot
import numpy
import pyproj
import pytest

from matplotlib_map_utils import ScaleBar, dual_bars, scale_bar, set_size
from matplotlib_map_utils.core.scale_bar import _convert_font_size, _measure_axis
from matplotlib_map_utils.layout.scale_bar import _config_bar, _config_seg, _expand_list, _format_numeric
from matplotlib_map_utils.validation.scale_bar import ScaleBarBarModel

BAR = {"projection": 3857}

### IMAGES ###


@pytest.mark.parametrize(
    "name, kwargs",
    [
        ("boxes", {}),
        ("ticks", {"style": "ticks"}),
        ("size_xs", {"size": "xs"}),
        ("size_sm", {"size": "sm"}),
        ("size_lg", {"size": "lg"}),
        ("miles", {"bar": BAR | {"unit": "mi"}}),
        ("max", {"bar": BAR | {"max": 200, "major_div": 2, "minor_div": 4}}),
        ("reverse", {"bar": BAR | {"reverse": True}}),
        ("rotation_45", {"bar": BAR | {"rotation": 45}, "size": "sm"}),
        ("rotation_90", {"bar": BAR | {"rotation": 90}, "size": "sm"}),
        ("minor_none", {"bar": BAR | {"max": 200, "major_div": 2, "minor_div": 4, "minor_type": "none"}}),
        (
            "minor_first",
            {
                "bar": BAR | {"max": 200, "major_div": 2, "minor_div": 4, "minor_type": "first"},
                "labels": {"style": "minor_first"},
            },
        ),
        (
            "colors",
            {"bar": BAR | {"facecolors": ["red", "yellow"], "edgecolors": "blue"}, "text": {"textcolor": "green"}},
        ),
        ("ticks_middle", {"style": "ticks", "bar": BAR | {"tick_loc": "middle", "tickcolors": "red"}}),
        ("labels_below", {"labels": {"loc": "below", "style": "first_last"}, "units": {"loc": "text"}}),
        ("units_opposite", {"units": {"loc": "opposite"}, "labels": {"style": "first_last"}}),
        ("aob", {"location": "lower left", "aob": {"facecolor": "white", "edgecolor": "black", "pad": 1}}),
    ],
)
def test_image(new_map, check_image, name, kwargs):
    fig, ax = new_map()
    scale_bar(ax, **({"bar": BAR, "location": "center"} | kwargs))
    check_image(fig, f"scale_bar_{name}")


@pytest.mark.parametrize("style", ["boxes", "ticks"])
def test_image_dual(new_map, check_image, style):
    fig, ax = new_map()
    dual_bars(
        ax, style=style, location="center", bar=BAR | {"minor_type": "none"}, bar_maxes=[100, 150], major_divs=[2, 3]
    )
    check_image(fig, f"dual_bars_{style}")


def test_image_dual_vertical(new_map, check_image):
    fig, ax = new_map(ylim=(0, 500_000), figsize=(3, 3))
    bar = BAR | {"minor_type": "none", "rotation": 90}
    dual_bars(ax, location="center", bar=bar, bar_maxes=[100, 150], major_divs=[2, 3])
    check_image(fig, "dual_bars_vertical")


### DRAWING ###


# Comparing a CRS to a string makes pyproj try to parse the string, which is very slow
# This checks for the comparison itself, as a time limit would depend on the machine
# see https://github.com/moss-xyz/matplotlib-map-utils/issues/22
def test_crs_is_never_compared_to_a_string(new_map, pixels, monkeypatch):
    original = pyproj.CRS.__eq__

    def _eq(self, other):
        assert not isinstance(other, str), f"A CRS was compared to the string '{other}'"
        return original(self, other)

    monkeypatch.setattr(pyproj.CRS, "__eq__", _eq)
    fig, ax = new_map()
    scale_bar(ax, bar=BAR | {"length": 1})
    pixels(fig)


# see https://github.com/moss-xyz/matplotlib-map-utils/issues/10 and /23
@pytest.mark.parametrize("size", ["xs", "sm", "md", "lg", "xl"])
@pytest.mark.parametrize("style", ["boxes", "ticks"])
def test_function_and_class_match(new_map, pixels, size, style):
    fig_func, ax = new_map()
    scale_bar(ax, size=size, style=style, bar=BAR)
    fig_class, ax = new_map()
    ax.add_artist(ScaleBar(size=size, style=style, bar=BAR))
    assert numpy.array_equal(pixels(fig_func), pixels(fig_class))


def test_set_size_matches_size(new_map, pixels):
    fig_size, ax = new_map()
    scale_bar(ax, size="lg", bar=BAR)
    fig_default, ax = new_map()
    set_size("large")
    scale_bar(ax, bar=BAR)
    assert numpy.array_equal(pixels(fig_size), pixels(fig_default))


def test_drawing_twice_is_stable_and_leaves_no_figures(new_map, pixels):
    fig, ax = new_map()
    scale_bar(ax, bar=BAR)
    first = pixels(fig)
    assert numpy.array_equal(first, pixels(fig))
    assert matplotlib.pyplot.get_fignums() == [fig.number]


# The bar is drawn as an image, so it has to be made at the resolution that is being saved, or it is blurry
# see https://github.com/moss-xyz/matplotlib-map-utils/issues/16
def test_saves_at_the_resolution_of_the_file(new_map):
    fig, ax = new_map()
    ax.add_artist(ScaleBar(bar=BAR))
    images = []
    for figure_dpi in (100, 300):
        fig.set_dpi(figure_dpi)
        file = io.BytesIO()
        fig.savefig(file, dpi=300)
        file.seek(0)
        images.append(matplotlib.pyplot.imread(file))
    assert numpy.array_equal(images[0], images[1])


@pytest.mark.parametrize("file_format", ["pdf", "svg"])
def test_saves_to_other_formats(new_map, file_format):
    sizes = []
    for add in (False, True):
        fig, ax = new_map()
        if add:
            scale_bar(ax, bar=BAR)
        file = io.BytesIO()
        fig.savefig(file, format=file_format, bbox_inches="tight")
        sizes.append(len(file.getvalue()))
    assert sizes[1] > sizes[0]


@pytest.mark.parametrize(
    "function, contents", [(scale_bar, matplotlib.offsetbox.OffsetImage), (dual_bars, matplotlib.offsetbox.VPacker)]
)
def test_returning_instead_of_drawing(new_map, function, contents):
    _, ax = new_map()
    before = len(ax.get_children())
    assert isinstance(function(ax, draw=False, bar=BAR), matplotlib.offsetbox.AnchoredOffsetbox)
    assert isinstance(function(ax, draw=False, return_aob=False, bar=BAR), contents)
    with pytest.warns(UserWarning, match="draw is set to True"):
        function(ax, draw=True, return_aob=False, bar=BAR)
    assert len(ax.get_children()) == before


def test_the_new_bar_is_returned(new_map, pixels):
    fig, ax = new_map()
    empty = pixels(fig)
    bar = scale_bar(ax, bar=BAR)
    assert isinstance(bar, ScaleBar)
    assert not numpy.array_equal(empty, pixels(fig))
    bar.remove()
    assert numpy.array_equal(empty, pixels(fig))


@pytest.mark.parametrize("kwargs", [{}, {"labels": None}, {"labels": True}])
def test_dual_bars_without_labels(new_map, pixels, kwargs):
    fig, ax = new_map()
    dual_bars(ax, bar=BAR, **kwargs)
    fig_empty, ax = new_map()
    dual_bars(ax, bar=BAR, labels={})
    assert numpy.array_equal(pixels(fig), pixels(fig_empty))


# Up to v4.1.4 this crashed for small bars, and large ones ended up nowhere near each other
@pytest.mark.parametrize("size, dpi", [("xs", 50), ("xs", 100), ("sm", 72), ("md", 100), ("lg", 300), ("xl", 200)])
@pytest.mark.parametrize("style", ["boxes", "ticks"])
@pytest.mark.parametrize(
    "bar, start", [({}, "left"), ({"reverse": True}, "right"), ({"rotation": 90}, "bottom"), ({"rotation": -90}, "top")]
)
def test_dual_bars_start_in_the_same_place(new_map, size, dpi, style, bar, start):
    # Each bar is a different color to the text, so that it can be found in the image
    colors = {"facecolors": "red", "edgecolors": "red", "tickcolors": "red", "basecolors": "red"}
    fig, ax = new_map(figsize=(5, 5), ylim=(0, 500_000))
    fig.set_dpi(dpi)
    pack = dual_bars(ax, draw=False, return_aob=False, size=size, style=style, bar=BAR | colors | bar)
    assert pack.align == start
    starts = []
    for image in pack.get_children():
        pixels = numpy.asarray(image.get_data()).astype(int)
        is_bar = (pixels[..., 0] > 150) & (pixels[..., 1] < 100) & (pixels[..., 3] > 20)
        across = numpy.flatnonzero(is_bar.any(axis=1 if start in ("top", "bottom") else 0))
        length = is_bar.shape[0 if start in ("top", "bottom") else 1]
        starts.append(across[0] if start in ("left", "top") else length - 1 - across[-1])
    # The edges are smoothed, so may be a different color for one pixel
    assert abs(starts[0] - starts[1]) <= 1


# Every component is needed to make a scale bar, so False can't hide them: it warns, and means the same as None
# From v4.1.0 to v4.1.3 these crashed, see https://github.com/moss-xyz/matplotlib-map-utils/issues/35
@pytest.mark.parametrize("function", [scale_bar, dual_bars])
@pytest.mark.parametrize("component", ["units", "labels", "text", "aob"])
def test_false_uses_the_defaults(new_map, pixels, function, component):
    fig_default, ax = new_map()
    function(ax, bar=BAR)
    fig_false, ax = new_map()
    with pytest.warns(UserWarning, match=f"{component} can't be turned off") as warned:
        function(ax, bar=BAR, **{component: False})
        fig_false.canvas.draw()
    assert len(warned) == 1  # and not once for every bar, or every time it is drawn
    assert numpy.array_equal(pixels(fig_default), pixels(fig_false))


@pytest.mark.parametrize("component", ["units", "labels", "text", "aob"])
def test_setting_false_resets_to_the_defaults(component):
    bar = ScaleBar(bar=BAR, **{component: {"pad": 3} if component == "aob" else {"fontsize": 30}})
    default = getattr(ScaleBar(bar=BAR), component)
    assert getattr(bar, component) != default
    with pytest.warns(UserWarning, match=f"{component} can't be turned off"):
        setattr(bar, component, False)
    assert getattr(bar, component) == default


# This was cropped off, so it was removed, but older code may still have it
# see https://github.com/moss-xyz/matplotlib-map-utils/issues/45
@pytest.mark.parametrize("component", ["labels", "units"])
def test_labels_and_units_reject_pad(new_map, component):
    _, ax = new_map()
    message = "use pad in aob instead"
    for function in (scale_bar, dual_bars):
        with pytest.raises(ValueError, match=message):
            function(ax, bar=BAR, **{component: {"pad": 5}})
    bar = ScaleBar(bar=BAR)
    with pytest.raises(ValueError, match=message):
        setattr(bar, component, {"pad": 5})
    # The settings of one bar can still be used for another
    assert "pad" not in getattr(bar, component)
    scale_bar(ax, bar=BAR, **{component: getattr(bar, component)})


def test_invalid_projection():
    with pytest.raises(ValueError, match="Invalid CRS"):
        ScaleBar(bar={"projection": "not a crs"})


### MEASURING ###


# The axis is 4.8 inches wide (96% of 5) and 500km across, and 2.4 inches tall and 250km across
def config_bar(ax, **bar):
    return _config_bar(_measure_axis(ax), ScaleBarBarModel(**(BAR | bar)).model_dump())


def test_max_sets_the_length(new_map):
    _, ax = new_map()
    bar_max, length, units, major, minor = config_bar(ax, max=100, major_div=2)
    assert (bar_max, units, major) == (100, "km", 2)
    assert length == pytest.approx(4.8 * 100 / 500)


def test_major_mult_matches_max(new_map):
    _, ax = new_map()
    assert config_bar(ax, major_mult=50, major_div=2)[:2] == pytest.approx(config_bar(ax, max=100, major_div=2)[:2])


# The documentation says that neither does anything on its own
@pytest.mark.parametrize(
    "option",
    [
        "major_div",
        "major_mult",
    ],
)
def test_major_options_alone_are_ignored(new_map, option):
    _, ax = new_map()
    with pytest.warns(UserWarning, match="must be supplied alongside"):
        bar = config_bar(ax, **{option: 3})
    assert bar == config_bar(ax)


def test_vertical_bars_use_the_height(new_map):
    # Twice as many kilometres per inch going up as going across
    _, ax = new_map(ylim=(0, 500_000))
    across = config_bar(ax, max=100, major_div=2)[1]
    up = config_bar(ax, max=100, major_div=2, rotation=90)[1]
    assert up == pytest.approx(across / 2)


@pytest.mark.parametrize("unit, metres", [("m", 1), ("km", 1000), ("ft", 0.3048), ("mi", 1609.344), ("nmi", 1852)])
def test_unit_conversion(new_map, unit, metres):
    _, ax = new_map()
    bar_max, length, units, *_ = config_bar(ax, unit=unit)
    assert units == unit
    # Whatever length was picked, it has to represent the right distance on the map
    assert bar_max * metres == pytest.approx(length / 4.8 * 500_000, rel=1e-3)


@pytest.mark.parametrize(
    "projection, per_inch", [("px", 100), ("pt", 72), ("PIXELS", 100), ("axis", 500_000 / 4.8), ("dx", 500_000 / 4.8)]
)
def test_custom_projections(new_map, projection, per_inch):
    _, ax = new_map()
    bar_max, length, units, *_ = config_bar(ax, projection=projection, max=per_inch, major_div=1)
    assert units == ""
    assert length == pytest.approx(1)


def test_degrees_warn_and_convert(new_map):
    # 5 degrees of longitude, centred on the equator, is ~556km
    _, ax = new_map(xlim=(0, 5), ylim=(-1.25, 1.25))
    with pytest.warns(UserWarning, match="uses degrees"):
        bar_max, length, units, *_ = config_bar(ax, projection=4326, unit="km", max=100, major_div=2)
    assert length == pytest.approx(4.8 * 100 / 556, rel=0.01)


# At 60 degrees north, going across is only half as far as going up
def test_degrees_depend_on_the_direction(new_map):
    _, ax = new_map(xlim=(20, 30), ylim=(57.5, 62.5))
    options = {"projection": 4326, "unit": "km", "max": 100, "major_div": 2}
    with pytest.warns(UserWarning, match="uses degrees"):
        across, up = (config_bar(ax, **options, rotation=r)[1] for r in (0, 90))
    assert across == pytest.approx(4.8 * 100 / 556, rel=0.01)
    assert up == pytest.approx(2.4 * 100 / 556, rel=0.01)


# Without a unit, maps that are more than 5km (or 5 miles) across use the larger one
@pytest.mark.parametrize(
    "projection, width, expected",
    [(3857, 4_900, "m"), (3857, 5_100, "km"), (2240, 5_280 * 4.9, "ft"), (2240, 5_280 * 5.1, "mi")],
)
def test_default_units(new_map, projection, width, expected):
    _, ax = new_map(xlim=(0, width), ylim=(0, width / 2))
    assert config_bar(ax, projection=projection)[2] == expected


@pytest.mark.parametrize(
    "minor_type, style, expected",
    [
        ("none", "major", ["0", "50", "100"]),
        ("none", "first_last", ["0", None, "100"]),
        ("none", "last_only", [None, None, "100"]),
        ("all", "major", ["0", None, "50", None, "100"]),
        ("all", "minor_all", ["0", "25", "50", "75", "100"]),
        ("all", "minor_first", ["0", "25", "50", None, "100"]),
        ("first", "major", ["0", None, "50", None, "100"]),  # the 4th is the spacer
    ],
)
def test_segment_labels(minor_type, style, expected):
    segments = _config_seg(100, 1, 2, 2, minor_type, style, None, ".2f", True)
    assert [s["label"] for s in segments] == expected


# Up to v4.1.4 some of these labels were missing, because of how decimals are rounded
@pytest.mark.parametrize("bar_max", [1, 7, 10, 100, 150, 200, 1000])
@pytest.mark.parametrize("minor_type", ["none", "first", "all"])
def test_major_labels_are_never_lost(bar_max, minor_type):
    for major_div in range(1, 11):
        # As exact fractions, so that the expected labels don't have the same rounding errors
        values = [fractions.Fraction(bar_max * d, major_div) for d in range(major_div + 1)]
        expected = [str(v) if v.denominator == 1 else f"{float(v):.2f}" for v in values]
        for minor_div in range(2, 6):
            segments = _config_seg(bar_max, 1, major_div, minor_div, minor_type, "major", None, ".2f", True)
            labels = [s["label"] for s in segments if s["label"] is not None]
            assert labels == expected, f"with {major_div} major and {minor_div} minor divisions"


def test_segment_custom_labels():
    with pytest.warns(UserWarning, match="Fewer labels"):
        segments = _config_seg(100, 1, 2, 1, "none", "major", ["start", 50], ".1f", True)
    assert [s["label"] for s in segments] == ["start", "50", None]


# Up to v4.1.4 this crashed, as the label is still a number if it isn't formatted
def test_units_can_be_added_to_labels_without_a_format(new_map):
    fig, ax = new_map()
    scale_bar(ax, bar=BAR | {"max": 100}, labels={"format": ""}, units={"loc": "text"})
    fig.canvas.draw()


def test_too_many_custom_labels():
    with pytest.warns(UserWarning, match="More labels"):
        segments = _config_seg(100, 1, 2, 1, "none", "major", ["a", None, "c", "d"], ".1f", True)
    assert [s["label"] for s in segments] == ["a", None, "c"]


def test_segment_widths_are_in_points():
    segments = _config_seg(100, 1, 2, 2, "all", "major", None, ".2f", True)
    assert [s["width"] for s in segments] == [36] * 5


def test_format_int():
    segments = _config_seg(100, 1, 2, 1, "none", "major", None, ".2f", False)
    assert [s["label"] for s in segments] == ["0.00", "50.00", "100.00"]


### HELPERS ###


def test_expand_list():
    assert _expand_list(["a", "b"], 5) == ["a", "b", "a", "b", "a"]
    assert _expand_list("a", 2) == ["a", "a"]
    assert _expand_list(["a"], 3, how="nfill") == ["a", None, None]


@pytest.mark.parametrize("value, fmt, expected", [(50.0, ".2f", "50"), (12.5, ".2f", "12.50"), (12.5, "", 12.5)])
def test_format_numeric(value, fmt, expected):
    assert _format_numeric(value, fmt) == expected


def test_convert_font_size():
    assert _convert_font_size(7) == 7
    assert _convert_font_size("medium") == matplotlib.rcParams["font.size"]
    assert _convert_font_size("large") > _convert_font_size("small")
