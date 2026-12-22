############################################################
# test_options.py checks that every option does something:
# each is changed on its own, and the drawing has to change too
# What the change should look like is covered by the other tests
############################################################

import matplotlib.patches
import matplotlib.transforms
import numpy
import pytest

from matplotlib_map_utils import InsetMap, indicate_detail, indicate_extent, inset_map, north_arrow, scale_bar
from matplotlib_map_utils.validation import inset_map as imt
from matplotlib_map_utils.validation import north_arrow as nat
from matplotlib_map_utils.validation import scale_bar as sbt


# A stand-in for a GeoDataFrame, as all InsetMap needs from its data is a plot() function
class Data:
    def plot(self, ax, color="black"):
        ax.plot([0, 1], [0, 1], color=color)


### DRAWING FUNCTIONS ###
# Each takes a blank map, and the options to draw with


def draw_scale_bar(ax, **kwargs):
    scale_bar(ax, **kwargs)


def draw_north_arrow(ax, **kwargs):
    north_arrow(ax, **kwargs)


def draw_inset(ax, **kwargs):
    InsetMap(**kwargs).create(ax, xticks=[], yticks=[])


def draw_indicator(function, ax, kwargs):
    iax = inset_map(ax, location="lower left", imsize=0.5, xticks=[], yticks=[])
    # The state of Georgia, on a map of the south-eastern US
    # The two CRS are tilted compared to each other, so that straighten has something to straighten
    iax.set(xlim=(500_000, 900_000), ylim=(100_000, 500_000))
    ax.set(xlim=(-10_500_000, -8_500_000), ylim=(3_000_000, 5_000_000))
    function(ax, iax, 3857, 3520, **kwargs)


def draw_extent(ax, **kwargs):
    draw_indicator(indicate_extent, ax, kwargs)


def draw_detail(ax, **kwargs):
    draw_indicator(indicate_detail, ax, kwargs)


### OPTIONS ###
# {option: the value to change it to}
# If an option only matters when others are set too, it is a tuple instead: (value, the other options)
# The other options are used in both drawings, so only the option being tested is different


# An option with a known bug: the marker has to be removed once it is fixed
def known_bug(value):
    return pytest.param(
        value, marks=pytest.mark.xfail(strict=True, raises=AssertionError, reason="known bug: this option is ignored")
    )


FRAME = {"aob": {"edgecolor": "black"}}
TICKS = {"style": "ticks"}
MINOR = {"bar": {"max": 200, "major_div": 2, "minor_div": 2, "minor_type": "all"}}

TEXT = {
    "fontsize": 20,
    "fontfamily": "serif",
    "fontstyle": "italic",
    "fontweight": "bold",
    "stroke_width": 4,
    "stroke_color": "red",
    "rotation": 45,
}

AOB = {
    "facecolor": "red",
    "edgecolor": "red",
    "alpha": (0.5, {"aob": {"facecolor": "red"}}),
    "pad": 2,
    "borderpad": 2,
    "prop": 30,
    "frameon": True,
    "bbox_to_anchor": (100, 100),
    "bbox_transform": (matplotlib.transforms.Affine2D().scale(1.5), {"aob": {"bbox_to_anchor": (100, 100)}}),
}

# (drawing function, component): (model, options)
# A component of None means that the options are passed directly to the function
OPTIONS = {
    (draw_scale_bar, None): (
        sbt.ScaleBarPrimaryModel,
        {
            "style": "ticks",
            "location": "lower left",
            "zorder": -1,
        },
    ),
    (draw_scale_bar, "bar"): (
        sbt.ScaleBarBarModel,
        {
            "projection": 2240,
            "unit": "mi",
            "rotation": 45,
            "max": 50,
            "length": 3,
            "height": 0.3,
            "reverse": True,
            "major_div": (4, {"bar": {"max": 200}}),
            "minor_div": (4, {"bar": {"max": 200, "major_div": 2, "minor_type": "all"}}),
            "minor_frac": (0.2, MINOR | TICKS),
            "minor_type": ("first", MINOR),
            "major_mult": (20, {"bar": {"major_mult": 50, "major_div": 2}}),
            "facecolors": ["red", "blue"],
            "edgecolors": "red",
            "edgewidth": 4,
            "tick_loc": ("middle", TICKS),
            "basecolors": ("red", TICKS),
            "tickcolors": ("red", TICKS),
            "tickwidth": (4, TICKS),
            "interpolation": ("bilinear", {"bar": {"raster_dpi": 50}}),
            "dpi_cor": (False, {"bar": {"raster_dpi": 50}}),
            "resample": (True, {"bar": {"raster_dpi": 300, "interpolation": "bilinear"}}),
            "raster_dpi": 50,
            "raster_dpi_scale": 0.5,
        },
    ),
    (draw_scale_bar, "labels"): (
        sbt.ScaleBarLabelsModel,
        TEXT
        | {
            "labels": ["a", "b", "c"],
            "format": (".1f", {"bar": {"max": 25, "major_div": 2}}),  # 12.5 is the only label that isn't a whole number
            "format_int": False,
            "style": "first_last",
            "loc": "below",
            "textcolors": ["red", "blue"],
            "rotation_mode": ("default", {"labels": {"rotation": 45}}),
            "sep": 20,
            "pad": known_bug((20, FRAME)),
        },
    ),
    (draw_scale_bar, "units"): (
        sbt.ScaleBarUnitsModel,
        TEXT
        | {
            "label": "kilometres",
            "loc": "text",
            "textcolor": "red",
            "rotation_mode": ("default", {"units": {"rotation": 45}}),
            "sep": (20, {"units": {"loc": "opposite"}}),
            "pad": known_bug((20, {"units": {"loc": "opposite"}} | FRAME)),
        },
    ),
    (draw_scale_bar, "text"): (
        sbt.ScaleBarTextModel,
        TEXT
        | {
            "textcolor": "red",
            "rotation_mode": ("default", {"text": {"rotation": 45}}),
        },
    ),
    (draw_scale_bar, "aob"): (sbt.ScaleBarAobModel, AOB),
    (draw_north_arrow, None): (
        nat.NorthArrowPrimaryModel,
        {
            "location": "lower left",
            "scale": 1,
            "zorder": -1,
        },
    ),
    (draw_north_arrow, "base"): (
        nat.NorthArrowBaseModel,
        {
            "coords": numpy.array([(0.2, 0), (0.8, 0), (0.5, 1), (0.2, 0)]),
            "facecolor": "red",
            "edgecolor": "red",
            "linewidth": 5,
            "zorder": known_bug(200),  # should be above the fancy arrow
        },
    ),
    (draw_north_arrow, "fancy"): (
        nat.NorthArrowFancyModel,
        {
            "coords": numpy.array([(0.2, 0), (0.8, 0), (0.5, 1), (0.2, 0)]),
            "facecolor": "red",
            "zorder": known_bug(-1),  # should be below the base arrow
        },
    ),
    (draw_north_arrow, "label"): (
        nat.NorthArrowLabelModel,
        TEXT
        | {
            "text": "North",
            "position": "top",
            "ha": ("left", {"label": {"text": "True\nNorth"}}),  # only matters when there is more than one line
            "va": "top",
            "color": "red",
            "zorder": known_bug(
                (-1, {"label": {"stroke_width": 40, "stroke_color": "red"}})
            ),  # should be below the base arrow, which the outline overlaps here
        },
    ),
    (draw_north_arrow, "shadow"): (
        nat.NorthArrowShadowModel,
        {
            "offset": (10, -10),
            "alpha": 0.1,
            "shadow_rgbFace": "red",
        },
    ),
    (draw_north_arrow, "pack"): (
        nat.NorthArrowPackModel,
        {
            "sep": 20,
            "align": "left",
            "pad": 20,
            "width": (100, FRAME),
            "height": (150, FRAME),
            "mode": ("expand", FRAME | {"pack": {"height": 150}}),
        },
    ),
    (draw_north_arrow, "aob"): (nat.NorthArrowAobModel, AOB),
    (draw_north_arrow, "rotation"): (
        nat.NorthArrowRotationModel,
        {
            "degrees": 35,
            "crs": (2193, {"rotation": {"crs": 3520, "reference": "center"}}),
            "reference": ("center", {"rotation": {"crs": 3520, "reference": "axis", "coords": (0, 0)}}),
            "coords": ((1, 1), {"rotation": {"crs": 3520, "reference": "axis", "coords": (0, 0)}}),
        },
    ),
    (draw_inset, None): (
        imt.InsetMapInsetModel,
        {
            "location": "center",
            "imsize": 0.5,
            "pad": 0.5,
            "coords": (0.6, 0.6),
            "to_plot": [{"data": Data()}],
            "zorder": -1,
        },
    ),
    (draw_inset, "to_plot"): (
        imt.InsetMapPlotModel,
        {
            "data": Data(),
            "kwargs": ({"color": "red"}, {"to_plot": {"data": Data()}}),
        },
    ),
    (draw_extent, None): (
        imt.InsetMapExtentModel,
        {
            "straighten": False,
            "pad": 0.5,
            "plot": False,
            "facecolor": "blue",
            "linecolor": "blue",
            "alpha": 0.1,
            "linewidth": 5,
            "zorder": -1,
        },
    ),
    (draw_detail, None): (
        imt.InsetMapDetailModel,
        {
            "straighten": False,
            "pad": 0.5,
            "plot": False,
            "facecolor": "blue",
            "linecolor": "blue",
            "alpha": (0.1, {"facecolor": "blue"}),
            "linewidth": 5,
            "zorder": -1,
        },
    ),
}

# These don't change the drawing: they are covered in test_inset_map.py instead
ELSEWHERE = {
    imt.InsetMapExtentModel: {"pax", "bax", "pcrs", "bcrs", "to_return"},
    imt.InsetMapDetailModel: {"to_return"},
}

# What each function needs to draw anything at all
REQUIRED = {
    draw_scale_bar: {"bar": {"projection": 3857}},
    draw_inset: {"to_plot": []},
}

### TESTS ###


# Combines two sets of options, including the contents of each component
def merge(a, b):
    merged = dict(a)
    for k, v in b.items():
        merged[k] = merge(merged[k], v) if isinstance(v, dict) and isinstance(merged.get(k), dict) else v
    return merged


def cases():
    for (function, component), (_, options) in OPTIONS.items():
        for option, value in options.items():
            marks = getattr(value, "marks", ())
            value = value.values[0] if marks else value
            # Values can be tuples too, so only one that ends in a dictionary has other options
            value, others = value if isinstance(value, tuple) and isinstance(value[-1], dict) else (value, {})
            name = "-".join(filter(None, [function.__name__.removeprefix("draw_"), component, option]))
            yield pytest.param(function, component, option, value, others, marks=marks, id=name)


@pytest.mark.parametrize("function, component, option, value, others", cases())
def test_option_changes_the_drawing(new_map, pixels, function, component, option, value, others):
    before = merge(REQUIRED.get(function, {}), others)
    after = merge(before, {component: {option: value}} if component else {option: value})
    images = []
    for kwargs in (before, after):
        fig, ax = new_map(figsize=(4, 4), ylim=(0, 500_000))
        # Covers the map, so that zorder has something to go behind
        ax.add_patch(matplotlib.patches.Rectangle((0, 0), 1, 1, transform=ax.transAxes, color="khaki", zorder=0))
        function(ax, **kwargs)
        images.append(pixels(fig))
    # Some options are ignored, but still nudge a few pixels by an invisible amount through rounding
    difference = numpy.abs(images[0].astype(int) - images[1]).max()
    assert difference > 10, f"Changing {option} made no visible difference"


# The size of the text sets the size of the padding
@pytest.mark.parametrize("function", [draw_scale_bar, draw_north_arrow])
def test_named_prop_changes_the_drawing(new_map, pixels, function):
    images = []
    for prop in ("xx-small", "small", "large"):
        fig, ax = new_map()
        function(ax, **REQUIRED.get(function, {}), aob={"prop": prop})
        images.append(pixels(fig))
    assert not numpy.array_equal(images[0], images[1])
    assert not numpy.array_equal(images[1], images[2])


# If this fails, an option was added without updating OPTIONS
@pytest.mark.parametrize("model, options", OPTIONS.values(), ids=lambda v: getattr(v, "__name__", ""))
def test_every_option_is_tested(model, options):
    assert set(model.model_fields) <= set(options) | ELSEWHERE.get(model, set())


# If this fails, a new component was added without any tests
@pytest.mark.parametrize("module", [sbt, nat, imt], ids=lambda m: m.__name__.split(".")[-1])
def test_every_component_is_tested(module):
    models = {
        v for k, v in vars(module).items() if k.endswith("Model") and getattr(v, "__module__", None) == module.__name__
    }
    assert models == {model for model, _ in OPTIONS.values() if model.__module__ == module.__name__}
