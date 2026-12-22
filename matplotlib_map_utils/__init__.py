# This handles importing of all the functions and classes
from .core.north_arrow import NorthArrow, north_arrow
from .core.scale_bar import ScaleBar, scale_bar, dual_bars
from .core.inset_map import InsetMap, inset_map, ExtentIndicator, indicate_extent, DetailIndicator, indicate_detail, inset_usa
from typing import Literal

# TypedDicts describing the config dictionaries accepted by the objects/functions above.
# These power editor intellisense (key + value autocomplete) and can be used by callers
# to annotate their own config variables; runtime validation is still handled by pydantic.
from .validation.scale_bar import (ScaleBarBarDict, ScaleBarLabelsDict, ScaleBarUnitsDict,
                                    ScaleBarTextDict, ScaleBarAobDict)
from .validation.north_arrow import (NorthArrowBaseDict, NorthArrowFancyDict, NorthArrowLabelDict,
                                      NorthArrowShadowDict, NorthArrowPackDict, NorthArrowAobDict,
                                      NorthArrowRotationDict)
from .validation.inset_map import InsetMapPlotDict

# This defines what wildcard imports should import
__all__ = ["NorthArrow", "north_arrow",
           "ScaleBar", "scale_bar", "dual_bars",
           "InsetMap","inset_map", "ExtentIndicator","indicate_extent", "DetailIndicator","indicate_detail", "inset_usa",
           "set_size",
           "ScaleBarBarDict", "ScaleBarLabelsDict", "ScaleBarUnitsDict", "ScaleBarTextDict", "ScaleBarAobDict",
           "NorthArrowBaseDict", "NorthArrowFancyDict", "NorthArrowLabelDict", "NorthArrowShadowDict",
           "NorthArrowPackDict", "NorthArrowAobDict", "NorthArrowRotationDict",
           "InsetMapPlotDict"]

from . import config
from .validation.shared import _get_size_key

def set_size(size: Literal["xs","xsmall","x-small",
                           "sm","small",
                           "md","medium",
                           "lg","large",
                           "xl","xlarge","x-large"]):
    
    # This will raise an error if the size is invalid
    config.DEFAULT_SIZE = _get_size_key(size)
