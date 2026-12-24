############################################################
# scale_bar.py contains all the main objects and functions
# for creating the scale bar artist rendered to plots
############################################################

### IMPORTING PACKAGES ###

# Default packages
import copy
import math
import warnings

# The types we use in this script
from typing import Literal

import matplotlib.artist
import matplotlib.font_manager
import matplotlib.lines
import matplotlib.offsetbox
import matplotlib.patches
import matplotlib.patheffects
import matplotlib.pyplot

# Math packages
import numpy

# Graphical packages
import PIL.Image
from matplotlib.backends.backend_agg import FigureCanvasAgg

# The information contained in our helper scripts (validation and defaults)
from .. import config
from ..layout.scale_bar import AxisSize, _config_bar_vert, _expand_list, _layout_bar
from ..validation import scale_bar as sbt
from ..validation.shared import _replace_false
from .shared import _create_box

### CLASSES ###


class ScaleBar(matplotlib.artist.Artist):
    ## INITIALIZATION ##
    def __init__(
        self,
        size: str = None,
        style: sbt.ScaleBarStyle = "boxes",
        location: sbt.Location = "upper right",
        bar: None | bool | sbt.ScaleBarBarDict = None,
        units: None | bool | sbt.ScaleBarUnitsDict = None,
        labels: None | bool | sbt.ScaleBarLabelsDict = None,
        text: None | bool | sbt.ScaleBarTextDict = None,
        aob: None | bool | sbt.ScaleBarAobDict = None,
        zorder: int = 99,
    ):
        # Starting up the object with the base properties of a matplotlib Artist
        matplotlib.artist.Artist.__init__(self)

        # If a dictionary is passed to any of the elements, validate that it is "correct", and then store the information
        # Note that we also merge the provided dict with the default style dict, so no keys are missing
        # Every component is needed to make a scale bar, so they can't be turned off

        ##### VALIDATING #####
        self._size = size if size is not None else config.DEFAULT_SIZE
        primary = sbt.ScaleBarPrimaryModel(style=style, location=location, zorder=zorder)
        self._style = primary.style
        self._location = primary.location
        self._zorder = primary.zorder

        # The properties below check each of these
        self.bar = bar
        # units and labels rely on text, so it has to be set first
        self._text = self._check_text(text)
        self._text_applied = copy.deepcopy(self._text)
        self.units = units
        self.labels = labels
        self.aob = aob

    ## TEXT ##
    # units and labels use the settings in text for anything they don't set themselves
    # _text_applied is the version of text that they currently use, which is out of date after a change to text
    # whether that is setting it (sb.text = {...}), or editing it directly (sb.text["fontsize"] = 14)

    def _check_text(self, val):
        (val,) = _replace_false(text=val)
        data = val.copy() if isinstance(val, dict) else {}
        data["size"] = self._size
        return sbt.ScaleBarTextModel(**data).model_dump()

    def _check_with_text(self, model, val):
        data = val.copy() if isinstance(val, dict) else {}
        data["size"] = self._size
        data["text"] = self._text_applied
        return model(**data).model_dump()

    # Passes on any changes to text. Settings that were chosen for units or labels themselves are left alone.
    def _apply_text(self):
        # array_equal, as colors can be arrays, which can't be compared with ==
        changes = {k: v for k, v in self._text.items() if not numpy.array_equal(v, self._text_applied[k])}
        for settings, chosen in ((self._units, self._units_chosen), (self._labels, self._labels_chosen)):
            for name, value in changes.items():
                # labels can have more than one color, so the name is different
                key = "textcolors" if name == "textcolor" and "textcolors" in settings else name
                # If it isn't the same as text was, then it was edited directly
                if key not in chosen and numpy.array_equal(settings[key], self._text_applied[name]):
                    settings[key] = value
        self._text_applied = copy.deepcopy(self._text)

    ## INTERNAL PROPERTIES ##
    # This allows for easy-updating of properties
    # Each property will have the same pair of functions
    # 1) calling the property itself returns its dictionary (ScaleBar.bar will output {...})
    # 2) passing a dictionary will update key values (ScaleBar.bar = {...} will update present keys)

    # style
    @property
    def style(self):
        return self._style

    @style.setter
    def style(self, val: Literal["boxes", "ticks"]):
        self._style = sbt.ScaleBarPrimaryModel(style=val, location=self._location, zorder=self._zorder).style

    # location/loc
    @property
    def location(self):
        return self._location

    @location.setter
    def location(
        self,
        val: Literal[
            "upper right",
            "upper left",
            "lower left",
            "lower right",
            "center left",
            "center right",
            "lower center",
            "upper center",
            "center",
        ],
    ):
        self._location = sbt.ScaleBarPrimaryModel(style=self._style, location=val, zorder=self._zorder).location

    @property
    def loc(self):
        return self._location

    @loc.setter
    def loc(
        self,
        val: Literal[
            "upper right",
            "upper left",
            "lower left",
            "lower right",
            "center left",
            "center right",
            "lower center",
            "upper center",
            "center",
        ],
    ):
        self._location = sbt.ScaleBarPrimaryModel(style=self._style, location=val, zorder=self._zorder).location

    # bar
    @property
    def bar(self):
        return self._bar

    @bar.setter
    def bar(self, val: dict):
        (val,) = _replace_false(bar=val)
        data = val.copy() if isinstance(val, dict) else {}
        data["size"] = self._size
        self._bar = sbt.ScaleBarBarModel(**data).model_dump()

    # units
    @property
    def units(self):
        self._apply_text()
        return self._units

    @units.setter
    def units(self, val: dict):
        (val,) = _replace_false(units=val)
        # None means the same as not choosing anything
        self._units_chosen = {k for k, v in val.items() if v is not None} if isinstance(val, dict) else set()
        self._units = self._check_with_text(sbt.ScaleBarUnitsModel, val)

    # labels
    @property
    def labels(self):
        self._apply_text()
        return self._labels

    @labels.setter
    def labels(self, val: dict):
        (val,) = _replace_false(labels=val)
        # None means the same as not choosing anything
        self._labels_chosen = {k for k, v in val.items() if v is not None} if isinstance(val, dict) else set()
        self._labels = self._check_with_text(sbt.ScaleBarLabelsModel, val)

    # text
    @property
    def text(self):
        return self._text

    @text.setter
    def text(self, val: dict):
        self._text = self._check_text(val)

    # aob
    @property
    def aob(self):
        return self._aob

    @aob.setter
    def aob(self, val: dict):
        (val,) = _replace_false(aob=val)
        data = val.copy() if isinstance(val, dict) else {}
        data["size"] = self._size
        self._aob = sbt.ScaleBarAobModel(**data).model_dump()

    # zorder
    @property
    def zorder(self):
        return self._zorder

    @zorder.setter
    def zorder(self, val: int):
        self._zorder = sbt.ScaleBarPrimaryModel(style=self._style, location=self._location, zorder=val).zorder

    ## COPY FUNCTION ##
    # This is solely to get around matplotlib's restrictions around re-using an artist across multiple axes
    # Instead, you can use add_artist() like normal, but with add_artist(na.copy())
    # Thank you to the cartopy team for helping fix a bug with this!
    def copy(self):
        return copy.deepcopy(self)

    ## DRAW FUNCTION ##
    # Calling ax.add_artist() on this object triggers the following draw() function
    # THANK YOU to matplotlib-scalebar for figuring this out
    # Note that we never specify the renderer - the axis takes care of it!
    def draw(self, renderer, *args, **kwargs):
        sb_artist = self._create_artist(self.axes, renderer)
        # This handles the actual drawing
        sb_artist.axes = self.axes
        sb_artist.set_figure(self.axes.get_figure())
        sb_artist.draw(renderer)

    # Everything has already been checked by this point, either when the bar was created or when a property was set
    # so these only have to draw it. This also uses any changes made directly to a property, such as sb.bar["max"] = 100
    def _create_artist(self, ax, renderer=None):
        return _create_box(self._create_image(ax, renderer), self._location, self._aob, self._zorder)

    # Just the image of the bar, without the box that places it on the map
    def _create_image(self, ax, renderer=None):
        self._apply_text()
        # Prefer renderer dpi, so exports stay sharp when savefig(dpi=...) differs from the figure construction dpi.
        raster_dpi, raster_dpi_scale = _resolve_raster_dpi(self._bar, ax.get_figure(), renderer=renderer)
        return _create_bar(ax, self._style, self._bar, self._units, self._labels, raster_dpi * raster_dpi_scale)


### DRAWING FUNCTIONS ###


def scale_bar(
    ax,
    draw=True,
    size: str = None,
    style: sbt.ScaleBarStyle = "boxes",
    location: sbt.Location = "upper right",
    bar: None | bool | sbt.ScaleBarBarDict = None,
    units: None | bool | sbt.ScaleBarUnitsDict = None,
    labels: None | bool | sbt.ScaleBarLabelsDict = None,
    text: None | bool | sbt.ScaleBarTextDict = None,
    aob: None | bool | sbt.ScaleBarAobDict = None,
    zorder: int = 99,
    return_aob: bool = True,
):
    sb_obj = ScaleBar(
        size=size,
        style=style,
        location=location,
        bar=bar,
        units=units,
        labels=labels,
        text=text,
        aob=aob,
        zorder=zorder,
    )
    # If desired, we can just return the rendered image in the final OffsetImage
    # This will override any aob or draw selections! Only the OffsetImage is returned!
    if return_aob == False:
        if aob is not None and aob is not False:
            warnings.warn(
                "return_aob is set to False, but aob is not None: the settings for aob will be ignored, and an OffsetImage will instead be provided, which can be placed in an AnchoredOffsetBox of your choosing."
            )
        if draw == True:
            warnings.warn(
                "return_aob is set to False, but draw is set to True: an OffsetImage of the ScaleBar will be returned by not drawn on the axis, which can be placed in an AnchoredOffsetBox of your choosing."
            )
            # Ensuring matplotlib knows the correct dimensions for everything, as we need it to be accurate
            ax.get_figure().draw_without_rendering()
        return sb_obj._create_image(ax)
    if draw == True:
        return ax.add_artist(sb_obj)
    # If not, we'll return the finished artist, for the user to place themselves
    return sb_obj._create_artist(ax)


# This is what actually creates the image of the bar, from settings that have already been checked by ScaleBar
def _create_bar(ax, style, bar, units, labels, raster_dpi):
    ##### CONFIGURING TEXT #####
    # Font size conversion: convert any string font sizes to numeric point sizes
    # This makes copies, so that a size like "small" is still up to date if matplotlib's settings change later
    units = units | {"fontsize": _convert_font_size(units["fontsize"])}
    labels = labels | {"fontsize": _convert_font_size(labels["fontsize"])}

    ##### MEASURING #####
    # This works out where everything goes, so what is left is to draw it
    layout = _layout_bar(_measure_axis(ax), style, bar, units, labels)

    # Creating a temporary figure and axis for rendering later
    fig_temp, ax_temp = _temp_figure(ax, dpi=raster_dpi)

    ##### BAR CONSTRUCTION #####

    bar_artists = []
    if layout.spacer is not None:
        bar_artists.append(_make_space(layout.spacer, layout.height))

    # Colors are repeated until there are enough for each of the boxes or ticks
    if style == "boxes":
        bar_facecolors = _expand_list(bar["facecolors"], len(layout.boxes), how="cycle")
        bar_edgecolors = _expand_list(bar["edgecolors"], len(layout.boxes), how="cycle")
        bar_artists += [
            _make_box(w, layout.height, f, e, bar["edgewidth"])
            for w, f, e in zip(layout.boxes, bar_facecolors, bar_edgecolors)
        ]
    elif style == "ticks":
        bar_basecolors = _expand_list(bar["basecolors"], len(layout.ticks), how="cycle")
        bar_tickcolors = _expand_list(bar["tickcolors"], len(layout.ticks), how="cycle")
        bar_artists.append(_make_ticks(fig_temp, layout.ticks, bar_basecolors, bar_tickcolors, bar["tickwidth"]))

    # If the units text is supposed to be aligned with the bar, then we add it to the end of the list in its own container
    if units["loc"] == "bar":
        bar_artists.append(_make_text(layout.units, "center_baseline", units["textcolor"], units))

    ##### LABEL CONSTRUCTION #####
    label_textcolors = _expand_list(labels["textcolors"], len(layout.labels), how="cycle")
    label_artists = [_make_text(l, "bottom", c, labels) for l, c in zip(layout.labels, label_textcolors)]

    ##### COMBINING #####

    # If needed, reverse the order of everything
    if bar["reverse"] == True:
        bar_artists.reverse()
        label_artists.reverse()

    # Creating an HPacker for each, with zero padding and zero separation
    bar_pack = matplotlib.offsetbox.HPacker(children=bar_artists, pad=0, sep=0, align="center")
    label_pack = matplotlib.offsetbox.HPacker(children=label_artists, pad=0, sep=0)

    # Storing the boxes and the text
    major_elements = [bar_pack, label_pack]

    # Reversing the order if we want the text above the bar
    if labels["loc"] == "above":
        major_elements.reverse()

    # Vertically stacking the elements
    # Only the space between them can be changed: any around the outside is cropped off when this is turned into an image
    major_pack = matplotlib.offsetbox.VPacker(
        children=major_elements, sep=labels["sep"], pad=0, align="right" if bar["reverse"] == True else "left"
    )

    # If the units are on the opposite side to the labels, then they are stacked with everything else
    if units["loc"] == "opposite":
        units_elements = [_make_text(layout.units, "center_baseline", units["textcolor"], units), major_pack]
        if labels["loc"] == "above":
            units_elements.reverse()
        major_pack = matplotlib.offsetbox.VPacker(
            children=units_elements, sep=units["sep"], pad=0, align="left" if bar["reverse"] == True else "right"
        )

    ##### RENDERING #####
    # Here, we have to render the scale bar as an image on the temporary fig and ax we made
    # This is because it is honestly too difficult to keep the image as-is and apply our rotations
    # Mainly because Matplotlib doesn't let you place a nested OffsetBox inside of an AuxTransformBox with a rotation applied

    # AOB will contain the final artist
    aob_box = matplotlib.offsetbox.AnchoredOffsetbox(loc="center", child=major_pack, frameon=False, pad=0, borderpad=0)
    # Function that will handle invisibly rendering our object, returning an image
    img_scale_bar = _render_as_image(fig_temp, ax_temp, aob_box, bar["rotation"])

    ##### FINAL RENDER #####

    # Placing the image in an OffsetBox, while rotating if desired
    # We have to set the zoom level to be relative to the DPI as well (image is in pixels)
    return matplotlib.offsetbox.OffsetImage(
        img_scale_bar,
        origin="upper",
        zoom=72 / fig_temp.dpi,
        interpolation=bar.get("interpolation", "none"),
        dpi_cor=bar.get("dpi_cor", True),
        resample=bar.get("resample", False),
    )


# This is a convenience function for creating two scale bars, with different units, aligned with each other
# The bars should be identical except for the units and the divisions
# NOTE: still under development, will tidy up if there is usage of it
def dual_bars(
    ax,
    draw=True,
    size: str = None,
    style: sbt.ScaleBarStyle = "boxes",
    location: sbt.Location = "upper right",
    units_dual=("mi", "km"),
    bar_maxes=(None, None),
    bar_lengths=(None, None),
    major_divs=(None, None),
    minor_divs=(None, None),
    bar: None | bool | sbt.ScaleBarBarDict = None,
    units: None | bool | sbt.ScaleBarUnitsDict = None,
    labels: None | bool | sbt.ScaleBarLabelsDict = None,
    text: None | bool | sbt.ScaleBarTextDict = None,
    aob: None | bool | sbt.ScaleBarAobDict = None,
    zorder: int = 99,
    pad=0,
    sep=0,
    return_aob: bool = True,
):

    # Doing this here as well means there is only one warning, instead of one for each bar
    bar, units, labels, text, aob = _replace_false(bar=bar, units=units, labels=labels, text=text, aob=aob)

    ##### CREATION #####
    # Setting up the order of some other settings (label location, tick location)
    labels_loc = ["above", "below"]
    ticks_loc = ["above", "below"]
    # Creating each bar in turn
    bars = []
    for unit, max, length, major_div, minor_div, label_loc, tick_loc in zip(
        units_dual, bar_maxes, bar_lengths, major_divs, minor_divs, labels_loc, ticks_loc
    ):
        # Making the settings for each possible selection
        bar_settings = {"unit": unit, "max": max, "length": length, "major_div": major_div, "minor_div": minor_div}
        if style == "ticks":
            bar_settings["tick_loc"] = tick_loc
        # None and True both mean "use the defaults", but the location still needs to be set
        label_settings = (labels if isinstance(labels, dict) else {}) | {"loc": label_loc}
        # Creating a bar
        bars.append(
            ScaleBar(
                size=size,
                style=style,
                location=location,
                bar=(bar if isinstance(bar, dict) else {}) | bar_settings,
                units=units,
                labels=label_settings,
                text=text,
                aob=aob,
                zorder=zorder,
            )
        )
    images = [b._create_image(ax) for b in bars]
    # Everything apart from the units and divisions is the same for both, so either can be used for the rest
    first = bars[0]

    ##### PACKING  #####
    # First need to know if we pack vertically or horizontally
    bar_vertical = _config_bar_vert(first.bar["rotation"])
    packer = matplotlib.offsetbox.VPacker if bar_vertical == False else matplotlib.offsetbox.HPacker
    if first.bar["reverse"] == True:
        align = "right" if bar_vertical == False else "top"
    else:
        align = "left" if bar_vertical == False else "bottom"

    # Packing the bars together, with a separator between them
    # The separator is a fixed size, and is not scaled with the bars - it represents the space between them
    pack = packer(children=images, align=align, pad=pad, sep=sep)

    ##### NUDGING #####
    # Finding if and how much we need to nudge either image
    # The box is left see-through for this, as it works by finding where the bars start
    hidden = {"facecolor": None, "edgecolor": None, "alpha": None}
    _align_dual(
        ax, _create_box(pack, first.location, first.aob | hidden, first.zorder), bar_vertical, first.bar["reverse"]
    )

    ##### FINAL RENDER #####
    # If desired, we can just return the final packer
    # This will override any aob or draw selections! Only the Packer is returned!
    if return_aob == False:
        if aob is not None:
            warnings.warn(
                "return_aob is set to False, but aob is not None: the settings for aob will be ignored, and a Packer will instead be provided, which can be placed in an AnchoredOffsetBox of your choosing."
            )
        if draw == True:
            warnings.warn(
                "return_aob is set to False, but draw is set to True: the settings for draw will be ignored, and a Packer will instead be provided, which can be placed in an AnchoredOffsetBox of your choosing."
            )
        return pack

    # Then the packer is placed in the final box
    aob_pack = _create_box(pack, first.location, first.aob, first.zorder)

    # Finally, adding to the axis
    if draw == True:
        _ = ax.add_artist(aob_pack)
    # If not, we'll return the finished artist, for the user to place themselves
    else:
        return aob_pack


### OTHER FUNCTIONS ###


# A function to convert font sizes that are passed as a string to points
def _convert_font_size(font_size):
    if type(font_size) != str:
        return font_size
    else:
        # Getting the current default font size
        default_font_size = matplotlib.rcParams["font.size"]
        # Creating the mapping of string size to multiplier
        # See https://github.com/matplotlib/matplotlib/blob/v3.5.1/lib/matplotlib/font_manager.py#L51-L62
        font_scalings = matplotlib.font_manager.font_scalings
        # Confirming the string is in the mapping
        if font_size in font_scalings.keys():
            # Getting the multiplier
            multiplier = font_scalings[font_size]
            # Calculating the new size
            size_points = default_font_size * multiplier
            # Returning the new size
            return size_points
        # If the string is not in the mapping, return the default size, and raise a warnings
        else:
            warnings.warn(
                f"The string {font_size} is not a valid font size. Using the default font size of {default_font_size} points."
            )
            return default_font_size


# The size and limits of the map, which is all that is needed to work out how long the bar should be
def _measure_axis(ax) -> AxisSize:
    dpi = ax.get_figure().dpi
    # get_window_extent() returns values in pixel coordinates
    # so dividing by dpi gets us the inches of the axis
    extent = ax.patch.get_window_extent()
    return AxisSize(extent.width / dpi, extent.height / dpi, ax.get_xlim(), ax.get_ylim(), dpi)


# A small function for creating a temporary figure based on a provided axis
def _temp_figure(ax, axis=False, visible=False, dpi=None):
    # Getting the figure of the provided axis
    fig = ax.get_figure()
    # If no dpi is passed, fall back to the figure dpi
    if dpi is None:
        dpi = fig.dpi
    # Getting the dimensions of the axis
    ax_bbox = ax.patch.get_window_extent()
    # Converting to inches and rounding up
    ax_dim = math.ceil(max(ax_bbox.height, ax_bbox.width) / fig.dpi)
    # Creating a new temporary figure
    fig_temp, ax_temp = matplotlib.pyplot.subplots(1, 1, figsize=(ax_dim * 1.5, ax_dim * 1.5), dpi=dpi)
    # Turning off the x and y labels if desired
    if axis == False:
        ax_temp.axis("off")
    # Turning off the backgrounds of the figure and axis
    if visible == False:
        fig_temp.patch.set_visible(False)
        ax_temp.patch.set_visible(False)
    # Returning
    return fig_temp, ax_temp


# An empty area, to keep the others in the right place
def _make_space(width, height):
    return matplotlib.offsetbox.DrawingArea(width=width, height=height, clip=False)


# An area with a rectangle that fills it
def _make_box(width, height, facecolor, edgecolor, linewidth):
    area = _make_space(width, height)
    rect = matplotlib.patches.Rectangle(
        (0, 0), width=width, height=height, facecolor=facecolor, edgecolor=edgecolor, linewidth=linewidth
    )
    area.add_artist(rect)
    return area


# An area with all of the ticks involved in it: major, minor, and the base line that constitutes the bar
# Unlike _make_box, this makes the whole bar at once
def _make_ticks(fig, ticks, basecolors, tickcolors, linewidth):
    # Creating a ATB to scale everything in inches
    area = matplotlib.offsetbox.AuxTransformBox(fig.dpi_scale_trans)
    # Note we split this in two: first doing the horizontal, then the vertical ticks
    # This is so they are drawn correctly (vertical on top of horizontal)
    # Each horizontal line goes from the last tick to this one, so the first tick doesn't have one
    start = 0
    for (x, _, _), color in zip(ticks[1:], basecolors):
        area.add_artist(
            matplotlib.lines.Line2D([start, x], [0, 0], color=color, linewidth=linewidth, solid_capstyle="butt")
        )
        start = x
    for (x, bottom, top), color in zip(ticks, tickcolors):
        area.add_artist(
            matplotlib.lines.Line2D(
                [x, x], [bottom, top], color=color, linewidth=linewidth, solid_capstyle="projecting"
            )
        )
    return area


# An area with text in it, unless there isn't any
# settings is the dictionary for either labels or units
def _make_text(layout, va, color, settings):
    area = _make_space(layout.width, layout.height)
    if layout.text is not None:
        # A path effect for the stroke, if needed
        stroke = []
        if settings["stroke_width"] > 0:
            stroke = [
                matplotlib.patheffects.withStroke(
                    linewidth=settings["stroke_width"], foreground=settings["stroke_color"]
                )
            ]
        text = matplotlib.text.Text(
            x=layout.x,
            y=layout.y,
            text=layout.text,
            va=va,
            ha=layout.ha,
            color=color,
            path_effects=stroke,
            **{
                k: settings[k]
                for k in ["fontsize", "fontfamily", "fontstyle", "fontweight", "rotation", "rotation_mode"]
            },
        )
        area.add_artist(text)
    return area


# During testing, noticed some issues with odd/prime numbers of divs causing misalignment of the bars by ~1 pixel
# So this is intended to check for alignment
def _align_dual(ax, artist, bar_vertical, reverse):
    # First, making a temporary axis to render the image
    fig_temp, ax_temp = _temp_figure(ax=ax)
    # Then, rendering the image, and getting back a 2D array
    img_temp = _render_as_image(fig_temp, ax_temp, copy.deepcopy(artist), rotation=0, remove=True)
    # Getting the image as an array
    arr_temp = numpy.array(img_temp)
    # Now, comparing when the top and bottom bars (or left and right) start to each other
    # This is done by finding the midpoint of the image (should be symmetric), and then looking ~15 pixels up and down the image
    if bar_vertical == True:
        dim = 1
    else:
        dim = 0
    midpoint = arr_temp.shape[dim] // 2
    dim_top = int(midpoint + 15)
    dim_bot = int(midpoint - 15)

    # Now, for each row at the specified height (or each column at the specified width for vertical artists),
    # find the first non-transparent pixel
    if bar_vertical == True:
        slice_top = arr_temp[:, dim_top, :].copy()
        slice_bot = arr_temp[:, dim_bot, :].copy()
    else:
        slice_top = arr_temp[dim_top, :, :].copy()
        slice_bot = arr_temp[dim_bot, :, :].copy()
    # We'll need to work backwards if reverse == True
    if reverse == True:
        slice_top = numpy.flip(slice_top, axis=dim)
        slice_bot = numpy.flip(slice_bot, axis=dim)
    # Now iterating through each slice to find the index of the first non-transparent pixel
    xtop = -1
    xbot = -1
    for it, pt in enumerate(slice_top):
        if pt[3] > 20:
            xtop = it
            break
    for ib, pb in enumerate(slice_bot):
        if pb[3] > 20:
            xbot = ib
            break
    # Finding the difference
    # If we weren't able to determine the right nudge amount, just return the original artist
    if xtop == -1 or xbot == -1 or xtop == xbot:
        return artist
    # Otherwise we are just calculating the difference in pixels,
    # Which is the number of blank rows/columns we need to add to align
    else:
        diff = xtop - xbot

    # Now, adding a row/column of blank pixels to create the alignment, as needed
    # Getting the child artist we need
    if diff < 0:
        child = artist.get_child().get_children()[1]
    else:
        child = artist.get_child().get_children()[0]
    # Creating the dimension of blank row/columns
    if bar_vertical == True:
        to_append = numpy.array([[[255, 0, 0, 0]] * child.get_data().shape[1]] * abs(diff))
        axis_append = 0
    else:
        to_append = numpy.array([[[255, 0, 0, 0]] * abs(diff)] * child.get_data().shape[0])
        axis_append = 1
    # Appending the blank row/column to the child artist
    if reverse == True:
        child.set_data(numpy.concatenate((child.get_data(), to_append), axis=axis_append))
    else:
        child.set_data(numpy.concatenate((to_append, child.get_data()), axis=axis_append))
    # Returning the new 2-bar artist
    return artist


# A function that handles invisibly rendering an artist and returning its image
def _render_as_image(fig, ax, artist, rotation, add=True, remove=True, close=True):
    # If needed, adding the artist to the axis
    if add == True:
        ax.add_artist(artist)
    # Render directly with Agg; a prior draw_without_rendering() can override
    # temporary figure DPI in some wrappers (e.g., UltraPlot), which makes
    # raster_dpi ineffective.
    canvas = FigureCanvasAgg(fig)
    # Draws the figure onto the canvas
    canvas.draw()
    # Converts the rendered figure to an RGBA(lpha) array
    rgba = numpy.asarray(canvas.buffer_rgba())
    # Converts the array to a PIL image object
    img = PIL.Image.fromarray(rgba)
    # Rotates the image
    img = img.rotate(rotation, expand=True)
    # Crops the transparent pixels out of the image
    img = img.crop(img.getbbox())
    # If needed, removing the artist from the axis
    if remove == True:
        artist.remove()
    # If needed, closing the figure, to ensure it doesn't render
    if close == True:
        matplotlib.pyplot.close(fig)
    # Returning the image
    return img


def _resolve_raster_dpi(bar, fig, renderer=None):
    """
    Resolve base raster DPI and raster scale for temporary rendering.
    """
    raster_dpi = bar.get("raster_dpi", None)
    if raster_dpi is None:
        raster_dpi = renderer.dpi if renderer is not None else fig.dpi
    raster_dpi_scale = bar.get("raster_dpi_scale", 1)
    return raster_dpi, raster_dpi_scale
