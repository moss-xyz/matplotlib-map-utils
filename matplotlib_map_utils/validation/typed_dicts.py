############################################################
# validation/typed_dicts.py lets editors suggest the settings
# (and their values) in dictionaries such as bar={"unit": "km"}
#
# DO NOT EDIT: this is written by tools/generate_typed_dicts.py,
# based on the models in the other files in this folder
############################################################

# These are never used to check anything: that is what the models are for
# total=False means that every key is optional, as only the ones being changed are needed

from typing import Any, TypedDict

from .shared import (
    BarUnit,
    FontFamily,
    FontStyle,
    FontWeight,
    HAlign,
    LabelPosition,
    LabelsLoc,
    LabelStyle,
    MinorType,
    PackAlign,
    PackMode,
    RotationMode,
    RotationReference,
    TickLoc,
    UnitsLoc,
    VAlign,
)


class NorthArrowBaseDict(TypedDict, total=False):
    coords: Any
    facecolor: Any
    edgecolor: Any
    linewidth: float | int


class NorthArrowFancyDict(TypedDict, total=False):
    coords: Any
    facecolor: Any


class NorthArrowLabelDict(TypedDict, total=False):
    text: str
    position: LabelPosition
    ha: HAlign
    va: VAlign
    fontsize: float | int | str
    fontfamily: FontFamily
    fontstyle: FontStyle
    color: Any
    fontweight: FontWeight
    stroke_width: float | int
    stroke_color: Any
    rotation: float | int


class NorthArrowShadowDict(TypedDict, total=False):
    offset: tuple[float | int, float | int]
    alpha: float | int | None
    shadow_rgbFace: Any


class NorthArrowPackDict(TypedDict, total=False):
    sep: float | int
    align: PackAlign
    pad: float | int
    width: float | int | None
    height: float | int | None
    mode: PackMode


class NorthArrowAobDict(TypedDict, total=False):
    facecolor: Any
    edgecolor: Any
    alpha: float | int | None
    pad: float | int
    borderpad: float | int
    prop: float | int | str
    frameon: bool
    bbox_to_anchor: Any
    bbox_transform: Any


class NorthArrowRotationDict(TypedDict, total=False):
    degrees: float | int | None
    crs: Any
    reference: RotationReference | None
    coords: tuple[float | int, float | int] | None


class ScaleBarBarDict(TypedDict, total=False):
    projection: Any
    unit: BarUnit | None
    rotation: float | int | None
    max: float | int | None
    length: float | int | None
    height: float | int | None
    reverse: bool
    major_div: int | None
    minor_div: int | None
    minor_frac: float | int | None
    minor_type: MinorType | None
    major_mult: float | int | None
    facecolors: Any
    edgecolors: Any
    edgewidth: float | int | None
    tick_loc: TickLoc | None
    basecolors: Any
    tickcolors: Any
    tickwidth: float | int | None
    interpolation: str | None
    dpi_cor: bool
    resample: bool
    raster_dpi: float | int | None
    raster_dpi_scale: float | int | None


class ScaleBarLabelsDict(TypedDict, total=False):
    labels: list[Any] | tuple[Any, ...] | None
    format: str
    format_int: bool
    style: LabelStyle
    loc: LabelsLoc | None
    fontsize: float | int | str | None
    textcolors: Any
    fontfamily: FontFamily | None
    fontstyle: FontStyle | None
    fontweight: FontWeight | None
    stroke_width: float | int | None
    stroke_color: Any
    rotation: float | int | None
    rotation_mode: RotationMode | None
    sep: float | int


class ScaleBarUnitsDict(TypedDict, total=False):
    label: str | None
    loc: UnitsLoc | None
    fontsize: float | int | str | None
    textcolor: Any
    fontfamily: FontFamily | None
    fontstyle: FontStyle | None
    fontweight: FontWeight | None
    stroke_width: float | int | None
    stroke_color: Any
    rotation: float | int | None
    rotation_mode: RotationMode | None
    sep: float | int


class ScaleBarTextDict(TypedDict, total=False):
    fontsize: float | int | str
    textcolor: Any
    fontfamily: FontFamily
    fontstyle: FontStyle
    fontweight: FontWeight
    stroke_width: float | int
    stroke_color: Any
    rotation: float | int | None
    rotation_mode: RotationMode | None


class ScaleBarAobDict(TypedDict, total=False):
    facecolor: Any
    edgecolor: Any
    alpha: float | int | None
    pad: float | int
    borderpad: float | int
    prop: float | int | str
    frameon: bool
    bbox_to_anchor: Any
    bbox_transform: Any


class InsetMapPlotDict(TypedDict, total=False):
    data: Any
    kwargs: dict[str, Any] | None
