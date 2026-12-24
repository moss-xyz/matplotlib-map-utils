############################################################
# test_properties.py checks that changing a setting on an existing object
# (such as bar.text = {...}) does the same as setting it from the start,
# and that copies can be used on other maps
############################################################

import inspect

import matplotlib
import numpy
import pydantic
import pytest

from matplotlib_map_utils import (
    DetailIndicator,
    ExtentIndicator,
    InsetMap,
    NorthArrow,
    ScaleBar,
    inset_map,
    north_arrow,
)

BAR = {"projection": 3857}


# A stand-in for a GeoDataFrame, as all InsetMap needs from its data is a plot() function
class Data:
    def plot(self, ax, color="black"):
        ax.plot([0, 1], [0, 1], color=color)


### DRAWING FUNCTIONS ###
# Each creates an object with one of the classes, and draws it on a blank map


def add_artist(ax, element):
    ax.add_artist(element)


def create_inset(ax, element):
    element.create(ax, xticks=[], yticks=[])


def create_indicator(ax, element):
    iax = inset_map(ax, location="lower left", imsize=0.5, xticks=[], yticks=[])
    # The same area as in test_options.py, where the two CRS are tilted compared to each other
    iax.set(xlim=(500_000, 900_000), ylim=(100_000, 500_000))
    ax.set(xlim=(-10_500_000, -8_500_000), ylim=(3_000_000, 5_000_000))
    element.create(ax, iax, 3857, 3520)


INDICATOR = {
    "to_return": None,  # doesn't change the drawing, so it can only be checked for errors
    "straighten": False,
    "pad": 0.5,
    "plot": False,
    "facecolor": "blue",
    "linecolor": "blue",
    "alpha": 0.1,
    "linewidth": 5,
    "zorder": -1,
}

# class: (drawing function, what is needed to draw anything at all, the value to change each setting to)
CLASSES = {
    ScaleBar: (
        add_artist,
        {"bar": BAR},
        {
            "style": "ticks",
            "location": "lower left",
            "bar": BAR | {"max": 100, "major_div": 4},
            "units": {"loc": "text"},
            "labels": {"style": "first_last"},
            "text": {"fontsize": 14, "textcolor": "red"},
            "aob": {"facecolor": "red"},
            "zorder": -1,
        },
    ),
    NorthArrow: (
        add_artist,
        {},
        {
            "location": "lower left",
            "scale": 0.25,
            "base": {"facecolor": "red"},
            "fancy": False,
            "label": {"text": "North"},
            "shadow": False,
            "pack": {"sep": 20},
            "aob": {"facecolor": "red"},
            "rotation": {"degrees": 35},
            "zorder": -1,
        },
    ),
    InsetMap: (
        create_inset,
        {},
        {
            "location": "center",
            "imsize": 0.5,
            "pad": 0.5,
            "coords": (0.6, 0.6),
            "transform": None,  # only matters alongside coords, which is covered in test_inset_map.py
            "to_plot": {"data": Data()},
            "zorder": -1,
        },
    ),
    ExtentIndicator: (create_indicator, {}, INDICATOR),
    DetailIndicator: (create_indicator, {}, INDICATOR),
}

CASES = [
    pytest.param(cls, name, value, id=f"{cls.__name__}-{name}")
    for cls, (_, _, settings) in CLASSES.items()
    for name, value in settings.items()
]


@pytest.fixture
def draw(new_map, pixels):
    def _draw(element):
        fig, ax = new_map(figsize=(4, 4), ylim=(0, 500_000))
        CLASSES[type(element)][0](ax, element)
        return pixels(fig)

    return _draw


@pytest.mark.parametrize("cls, name, value", CASES)
def test_setting_it_later_is_the_same(draw, cls, name, value):
    required = CLASSES[cls][1]
    changed = cls(**required)
    setattr(changed, name, value)
    assert numpy.array_equal(draw(changed), draw(cls(**(required | {name: value}))))


# The settings can also be edited directly, such as bar.labels["style"] = "first_last"
@pytest.mark.parametrize(
    "cls, name, value", [p for p in CASES if p.values[0] in (ScaleBar, NorthArrow) and isinstance(p.values[2], dict)]
)
def test_editing_it_in_place_is_the_same(new_map, pixels, draw, cls, name, value):
    required = CLASSES[cls][1]
    fig, ax = new_map(figsize=(4, 4), ylim=(0, 500_000))
    element = cls(**required)
    ax.add_artist(element)
    before = pixels(fig)
    for option, v in value.items():
        getattr(element, name)[option] = v
    after = pixels(fig)
    assert not numpy.array_equal(before, after)
    assert numpy.array_equal(after, draw(cls(**(required | {name: value}))))


# This is shown in the documentation, but from v4.1.0 to v4.1.4 setting text later did nothing
def test_setting_text_later_changes_the_drawing(draw):
    bar = ScaleBar(bar=BAR)
    before = draw(bar.copy())
    bar.text = {"fontfamily": "serif"}
    assert not numpy.array_equal(before, draw(bar))


def test_editing_text_leaves_other_edits_alone():
    bar = ScaleBar(bar=BAR, units={"fontsize": 10})
    bar.labels["fontsize"] = 14
    bar.text["fontsize"] = 6
    bar.text["textcolor"] = numpy.array([1, 0, 0])
    assert (bar.labels["fontsize"], bar.units["fontsize"]) == (14, 10)
    assert [*bar.labels["textcolors"]] == [*bar.units["textcolor"]] == [1, 0, 0]
    # A new set of labels uses the text as it is now
    bar.labels = {"style": "first_last"}
    assert bar.labels["fontsize"] == 6


def test_editing_one_arrow_leaves_the_defaults_alone():
    NorthArrow().base["coords"][:] = 0
    assert NorthArrow().base["coords"].any()


# text is only used for what labels and units don't set themselves, whichever is set first
def test_text_does_not_replace_labels_or_units(draw):
    options = {"labels": {"fontsize": 14}, "units": {"textcolor": "blue"}, "text": {"fontsize": 6, "textcolor": "red"}}
    expected = ScaleBar(bar=BAR, **options)
    for order in (["labels", "units", "text"], ["text", "units", "labels"]):
        bar = ScaleBar(bar=BAR)
        for name in order:
            setattr(bar, name, options[name])
        assert (bar.labels, bar.units) == (expected.labels, expected.units)
    # Setting it again replaces what the last one did
    expected.text = None
    assert expected.labels["fontsize"] == 14
    assert expected.labels["textcolors"] == ScaleBar(bar=BAR).labels["textcolors"]


@pytest.mark.parametrize("cls", [ScaleBar, NorthArrow, InsetMap, ExtentIndicator, DetailIndicator])
def test_loc_and_kwargs(cls):
    element = cls(**CLASSES[cls][1])
    if "location" in CLASSES[cls][2]:
        element.loc = "center"
        assert element.location == element.loc == "center"
    if hasattr(element, "kwargs"):
        element.kwargs = {"a": 1}
        element.kwargs = {"b": 2}
        assert element.kwargs == {"a": 1, "b": 2}
        with pytest.raises(ValueError, match="expects a dictionary"):
            element.kwargs = "a"


# Settings are checked when they are set, so there is no need to do it again every time the map is drawn
# see https://github.com/moss-xyz/matplotlib-map-utils/issues/28
@pytest.mark.parametrize("cls", [ScaleBar, NorthArrow])
def test_drawing_does_not_check_the_settings_again(new_map, monkeypatch, cls):
    fig, ax = new_map()
    ax.add_artist(cls(**CLASSES[cls][1]))

    def _fail(*args, **kwargs):
        raise AssertionError("The settings were checked again")

    monkeypatch.setattr(pydantic.BaseModel, "__init__", _fail)
    monkeypatch.setattr(pydantic.BaseModel, "model_validate", _fail)
    fig.canvas.draw()


# Sizes like "small" depend on matplotlib's settings when the map is drawn, not when the object was created
@pytest.mark.parametrize(
    "cls, options",
    [(ScaleBar, {"bar": BAR, "text": {"fontsize": "large"}}), (NorthArrow, {"label": {"fontsize": "large"}})],
)
def test_named_font_sizes_stay_up_to_date(draw, cls, options):
    element = cls(**options)
    before = draw(element.copy())
    matplotlib.rcParams["font.size"] = 20
    after = draw(element.copy())
    assert not numpy.array_equal(before, after)
    assert numpy.array_equal(after, draw(cls(**options)))


# Up to v4.1.4 the arrow had no size when it was returned instead of drawn, unless scale was set
def test_returned_arrow_is_the_same(new_map, pixels):
    images = []
    for draw_it in (True, False):
        fig, ax = new_map()
        arrow = north_arrow(ax, draw=draw_it)
        if not draw_it:
            ax.add_artist(arrow)
        images.append(pixels(fig))
    assert numpy.array_equal(*images)


# matplotlib doesn't allow the same artist on two maps, so copies are needed to use one on both
@pytest.mark.parametrize("cls", CLASSES, ids=lambda c: c.__name__)
def test_copies(draw, cls):
    _, required, settings = CLASSES[cls]
    original = cls(**required)
    first, second = original.copy(), original.copy()
    first_drawn = draw(first)
    assert numpy.array_equal(first_drawn, draw(second))
    # Changing a copy leaves the original alone
    changed = original.copy()
    changed.zorder = settings["zorder"]
    assert original.zorder != changed.zorder
    assert numpy.array_equal(first_drawn, draw(original))


# If this fails, a setting was added without updating CLASSES
@pytest.mark.parametrize("cls", CLASSES, ids=lambda c: c.__name__)
def test_every_setting_is_tested(cls):
    # size only picks the defaults when the object is created, so it can't be changed later
    settings = set(inspect.signature(cls).parameters) - {"size", "kwargs"}
    assert settings == set(CLASSES[cls][2])
