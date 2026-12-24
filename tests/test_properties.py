############################################################
# test_properties.py checks that changing a setting on an existing object
# (such as bar.text = {...}) does the same as setting it from the start,
# and that copies can be used on other maps
############################################################

import inspect

import numpy
import pytest

from matplotlib_map_utils import DetailIndicator, ExtentIndicator, InsetMap, NorthArrow, ScaleBar, inset_map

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


# This is shown in the documentation, but from v4.1.0 to v4.1.4 setting text later did nothing
def test_setting_text_later_changes_the_drawing(draw):
    bar = ScaleBar(bar=BAR)
    before = draw(bar.copy())
    bar.text = {"fontfamily": "serif"}
    assert not numpy.array_equal(before, draw(bar))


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
