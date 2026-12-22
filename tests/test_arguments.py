############################################################
# test_arguments.py checks what the classes and functions
# have in common: the order of their arguments, and their sizes
############################################################

import inspect

import pytest

from matplotlib_map_utils import (
    DetailIndicator,
    ExtentIndicator,
    InsetMap,
    NorthArrow,
    ScaleBar,
    dual_bars,
    indicate_detail,
    indicate_extent,
    inset_map,
    north_arrow,
    scale_bar,
    set_size,
)

PAIRS = [
    (ScaleBar, scale_bar),
    (NorthArrow, north_arrow),
    (InsetMap, inset_map),
    (ExtentIndicator, indicate_extent),
    (DetailIndicator, indicate_detail),
]

# Only accepted by either the class or the function, so they can't be compared
ONE_ONLY = {"ax", "draw", "return_aob", "to_plot", "pax", "bax", "iax", "pcrs", "bcrs", "icrs"}


def arguments(function):
    return [a for a in inspect.signature(function).parameters if a not in ONE_ONLY]


@pytest.mark.parametrize("cls, function", PAIRS, ids=lambda v: v.__name__)
def test_class_and_function_have_the_same_order(cls, function):
    assert arguments(cls) == arguments(function)


def test_indicators_have_the_same_order():
    assert arguments(ExtentIndicator) == arguments(DetailIndicator)


@pytest.mark.parametrize(
    "function", [ScaleBar, scale_bar, dual_bars, NorthArrow, north_arrow, InsetMap, inset_map], ids=lambda f: f.__name__
)
def test_size_is_first(function):
    assert arguments(function)[0] == "size"


# As size is first, a location passed without its name ends up there
# Before v4.1.4 this was ignored, see https://github.com/moss-xyz/matplotlib-map-utils/issues/44
@pytest.mark.parametrize("size", ["lower left", "bogus", 1])
def test_invalid_sizes_fail(new_map, size):
    _, ax = new_map()
    bar = {"projection": 3857}
    for create in (
        lambda: ScaleBar(size, bar=bar),
        lambda: scale_bar(ax, size=size, bar=bar),
        lambda: dual_bars(ax, size=size, bar=bar),
        lambda: NorthArrow(size),
        lambda: north_arrow(ax, size=size),
        lambda: InsetMap(size),
        lambda: inset_map(ax, size),
        lambda: set_size(size),
    ):
        with pytest.raises(ValueError, match="Invalid size"):
            create()
