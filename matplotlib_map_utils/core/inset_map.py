############################################################
# inset_map.py contains all the main objects and functions
# for creating the inset map axis and its indicators
############################################################

### IMPORTING PACKAGES ###

# Default packages
import copy

# The types we use in this script
from typing import Any, Literal

# Graphical packages
import matplotlib
import matplotlib.artist
import matplotlib.colors
import matplotlib.lines
import matplotlib.patches

# Math packages
import numpy

# The information contained in our helper scripts (validation and defaults)
from pydantic import TypeAdapter

from .. import config
from ..layout.inset_map import _connect_corners, _find_extent, _place_inset
from ..validation import inset_map as imt

### CLASSES ###
# Note these are really just to be convenient when storing the
# configuration options that are used by the drawing functions instead


# The main object model of the inset map
class InsetMap(matplotlib.artist.Artist):
    ## INITIALIZATION ##
    def __init__(
        self,
        size: str = None,
        location: imt.Location = "lower left",
        imsize: Any = None,
        pad: Any = None,
        coords: Any = None,
        transform=None,
        to_plot: None | list[imt.InsetMapPlotDict] = None,
        zorder: int = 99,
        **kwargs,
    ):
        # Starting up the object with the base properties of a matplotlib Artist
        matplotlib.artist.Artist.__init__(self)

        self._size = size if size is not None else config.DEFAULT_SIZE
        # Validating each of the passed parameters
        # We pass size to the validator, which automatically applies the defaults if imsize/pad are None
        kwargs_model = {
            "location": location,
            "coords": coords,
            "to_plot": to_plot,
            "zorder": zorder,
            "size": self._size,
        }
        if imsize is not None:
            kwargs_model["imsize"] = imsize
        if pad is not None:
            kwargs_model["pad"] = pad

        inset_model = imt.InsetMapInsetModel(**kwargs_model)
        self._location = inset_model.location
        self._imsize = inset_model.imsize
        self._pad = inset_model.pad
        self._coords = inset_model.coords
        self._to_plot = inset_model.model_dump(exclude_unset=True).get("to_plot", None)
        self._zorder = inset_model.zorder

        self._transform = transform  # not validated!
        self._kwargs = kwargs  # not validated!

    ## INTERNAL PROPERTIES ##
    # This allows for easy-updating of properties
    # Each property will have the same pair of functions
    # 1) calling the property itself returns its value (InsetMap.imsize will output (width,height))
    # 2) passing a value will update it (InsetMap.imsize = (width,height) will update it)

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
        self._location = TypeAdapter(imt.InsetMapInsetModel.model_fields["location"].annotation).validate_python(val)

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
        self._location = TypeAdapter(imt.InsetMapInsetModel.model_fields["location"].annotation).validate_python(val)

    # imsize
    @property
    def imsize(self):
        return self._imsize

    @imsize.setter
    def imsize(self, val):
        if val is not None:
            self._imsize = TypeAdapter(imt.InsetMapInsetModel.model_fields["imsize"].annotation).validate_python(val)
        else:
            self._imsize = imt.InsetMapInsetModel(size=self._size, location=self._location, zorder=self._zorder).imsize

    # pad
    @property
    def pad(self):
        return self._pad

    @pad.setter
    def pad(self, val):
        if val is not None:
            self._pad = TypeAdapter(imt.InsetMapInsetModel.model_fields["pad"].annotation).validate_python(val)
        else:
            self._pad = imt.InsetMapInsetModel(size=self._size, location=self._location, zorder=self._zorder).pad

    # coords
    @property
    def coords(self):
        return self._coords

    @coords.setter
    def coords(self, val):
        self._coords = TypeAdapter(imt.InsetMapInsetModel.model_fields["coords"].annotation).validate_python(val)

    # transform
    @property
    def transform(self):
        return self._transform

    @transform.setter
    def transform(self, val):
        self._transform = val

    # kwargs
    @property
    def kwargs(self):
        return self._kwargs

    @kwargs.setter
    def kwargs(self, val):
        if isinstance(val, dict):
            self._kwargs = self._kwargs | val
        else:
            raise ValueError("kwargs expects a dictionary, please try again")

    # to_plot
    @property
    def to_plot(self):
        return self._to_plot

    @to_plot.setter
    def to_plot(self, val):
        if val is not None:
            # Auto-wrap a single dict into a list
            if isinstance(val, dict):
                val = [val]
            validated = TypeAdapter(imt.InsetMapInsetModel.model_fields["to_plot"].annotation).validate_python(val)
            self._to_plot = [d.model_dump(exclude_unset=True) if d is not None else None for d in validated]
        else:
            self._to_plot = None

    # zorder
    @property
    def zorder(self):
        return self._zorder

    @zorder.setter
    def zorder(self, val):
        self._zorder = TypeAdapter(imt.InsetMapInsetModel.model_fields["zorder"].annotation).validate_python(val)

    ## COPY FUNCTION ##
    # This is solely to get around matplotlib's restrictions around re-using an artist across multiple axes
    # Instead, you can use add_artist() like normal, but with add_artist(na.copy())
    # Thank you to the cartopy team for helping fix a bug with this!
    def copy(self):
        return copy.deepcopy(self)

    ## CREATE FUNCTION ##
    # Calling InsetMap.create(ax) will create an inset map with the specified parameters on the given axis
    # Note that this is different than the way NorthArrows and ScaleBars are rendered (via draw/add_artist())!
    def create(self, pax, **kwargs):
        # Can re-use the drawing function we already established, but return the object instead
        iax = inset_map(
            ax=pax,
            size=self._size,
            location=self._location,
            imsize=self._imsize,
            pad=self._pad,
            coords=self._coords,
            transform=self._transform,
            zorder=self._zorder,
            **self._kwargs,
            **kwargs,
        )

        # If data is passed to to_plot, then we plot that on the newly created axis as well
        for d in self._to_plot or []:
            if d is not None:
                if "kwargs" in d.keys():
                    d["data"].plot(ax=iax, **d["kwargs"])
                else:
                    d["data"].plot(ax=iax)
        # Instead of "drawing", we have to return the axis, for further manipulation
        return iax


# The main object model of the extent indicator
class ExtentIndicator(matplotlib.artist.Artist):
    ## INITIALIZATION ##
    def __init__(
        self,
        to_return: None | imt.ExtentReturn = None,
        straighten: bool = True,
        pad: Any = 0.05,
        plot: bool = True,
        facecolor: Any = "red",
        linecolor: Any = "red",
        alpha: Any = 0.5,
        linewidth: Any = 1,
        zorder: int = 99,
        **kwargs,
    ):
        # Starting up the object with the base properties of a matplotlib Artist
        matplotlib.artist.Artist.__init__(self)

        # Validating each of the passed parameters
        self._to_return = TypeAdapter(imt.InsetMapExtentModel.model_fields["to_return"].annotation).validate_python(
            to_return
        )
        self._straighten = TypeAdapter(imt.InsetMapExtentModel.model_fields["straighten"].annotation).validate_python(
            straighten
        )
        self._pad = TypeAdapter(imt.InsetMapExtentModel.model_fields["pad"].annotation).validate_python(pad)
        self._plot = TypeAdapter(imt.InsetMapExtentModel.model_fields["plot"].annotation).validate_python(plot)
        self._facecolor = TypeAdapter(imt.InsetMapExtentModel.model_fields["facecolor"].annotation).validate_python(
            facecolor
        )
        self._linecolor = TypeAdapter(imt.InsetMapExtentModel.model_fields["linecolor"].annotation).validate_python(
            linecolor
        )
        self._alpha = TypeAdapter(imt.InsetMapExtentModel.model_fields["alpha"].annotation).validate_python(alpha)
        self._linewidth = TypeAdapter(imt.InsetMapExtentModel.model_fields["linewidth"].annotation).validate_python(
            linewidth
        )
        self._zorder = TypeAdapter(imt.InsetMapExtentModel.model_fields["zorder"].annotation).validate_python(zorder)

        self._kwargs = kwargs  # not validated!

    ## INTERNAL PROPERTIES ##
    # This allows for easy-updating of properties
    # Each property will have the same pair of functions
    # 1) calling the property itself returns its value (ExtentIndicator.facecolor will output color)
    # 2) passing a value will update it (ExtentIndicator.facecolor = color will update it)

    # to_return
    @property
    def to_return(self):
        return self._to_return

    @to_return.setter
    def to_return(self, val):
        self._to_return = TypeAdapter(imt.InsetMapExtentModel.model_fields["to_return"].annotation).validate_python(val)

    # straighten
    @property
    def straighten(self):
        return self._straighten

    @straighten.setter
    def straighten(self, val):
        self._straighten = TypeAdapter(imt.InsetMapExtentModel.model_fields["straighten"].annotation).validate_python(
            val
        )

    # pad
    @property
    def pad(self):
        return self._pad

    @pad.setter
    def pad(self, val):
        self._pad = TypeAdapter(imt.InsetMapExtentModel.model_fields["pad"].annotation).validate_python(val)

    # plot
    @property
    def plot(self):
        return self._plot

    @plot.setter
    def plot(self, val):
        self._plot = TypeAdapter(imt.InsetMapExtentModel.model_fields["plot"].annotation).validate_python(val)

    # facecolor
    @property
    def facecolor(self):
        return self._facecolor

    @facecolor.setter
    def facecolor(self, val):
        self._facecolor = TypeAdapter(imt.InsetMapExtentModel.model_fields["facecolor"].annotation).validate_python(val)

    # linecolor
    @property
    def linecolor(self):
        return self._linecolor

    @linecolor.setter
    def linecolor(self, val):
        self._linecolor = TypeAdapter(imt.InsetMapExtentModel.model_fields["linecolor"].annotation).validate_python(val)

    # alpha
    @property
    def alpha(self):
        return self._alpha

    @alpha.setter
    def alpha(self, val):
        self._alpha = TypeAdapter(imt.InsetMapExtentModel.model_fields["alpha"].annotation).validate_python(val)

    # linewidth
    @property
    def linewidth(self):
        return self._linewidth

    @linewidth.setter
    def linewidth(self, val):
        self._linewidth = TypeAdapter(imt.InsetMapExtentModel.model_fields["linewidth"].annotation).validate_python(val)

    # zorder
    @property
    def zorder(self):
        return self._zorder

    @zorder.setter
    def zorder(self, val):
        self._zorder = TypeAdapter(imt.InsetMapExtentModel.model_fields["zorder"].annotation).validate_python(val)

    # kwargs
    @property
    def kwargs(self):
        return self._kwargs

    @kwargs.setter
    def kwargs(self, val):
        if isinstance(val, dict):
            self._kwargs = self._kwargs | val
        else:
            raise ValueError("kwargs expects a dictionary, please try again")

    ## COPY FUNCTION ##
    # This is solely to get around matplotlib's restrictions around re-using an artist across multiple axes
    # Instead, you can use add_artist() like normal, but with add_artist(na.copy())
    # Thank you to the cartopy team for helping fix a bug with this!
    def copy(self):
        return copy.deepcopy(self)

    ## CREATE FUNCTION ##
    # Calling ExtentIndicator.create(ax) will create an inset map with the specified parameters on the given axis
    # Note that this is different than the way NorthArrows and ScaleBars are rendered (via draw/add_artist())!
    def create(self, pax: matplotlib.axes.Axes, bax: matplotlib.axes.Axes, pcrs: Any, bcrs: Any, **kwargs):

        # Can re-use the drawing function we already established, but return the object instead
        exi = indicate_extent(
            pax=pax,
            bax=bax,
            pcrs=pcrs,
            bcrs=bcrs,
            to_return=self._to_return,
            straighten=self._straighten,
            pad=self._pad,
            plot=self._plot,
            facecolor=self._facecolor,
            linecolor=self._linecolor,
            alpha=self._alpha,
            linewidth=self._linewidth,
            zorder=self._zorder,
            **self._kwargs,
            **kwargs,
        )

        # The indicator will be drawn automatically if plot is True
        # If we have anything to return from to_return, we will do so here
        if exi is not None:
            return exi


# The main object model of the detail indicator
class DetailIndicator(matplotlib.artist.Artist):
    ## INITIALIZATION ##
    def __init__(
        self,
        to_return: None | imt.DetailReturn = None,
        straighten: bool = True,
        pad: Any = 0.05,
        plot: bool = True,
        facecolor: Any = "none",
        linecolor: Any = "black",
        alpha: Any = 1,
        linewidth: Any = 1,
        zorder: int = 99,
        **kwargs,
    ):
        # Starting up the object with the base properties of a matplotlib Artist
        matplotlib.artist.Artist.__init__(self)

        # Validating each of the passed parameters
        self._to_return = TypeAdapter(imt.InsetMapDetailModel.model_fields["to_return"].annotation).validate_python(
            to_return
        )
        self._straighten = TypeAdapter(imt.InsetMapExtentModel.model_fields["straighten"].annotation).validate_python(
            straighten
        )
        self._pad = TypeAdapter(imt.InsetMapExtentModel.model_fields["pad"].annotation).validate_python(pad)
        self._plot = TypeAdapter(imt.InsetMapExtentModel.model_fields["plot"].annotation).validate_python(plot)
        self._facecolor = TypeAdapter(imt.InsetMapExtentModel.model_fields["facecolor"].annotation).validate_python(
            facecolor
        )
        self._linecolor = TypeAdapter(imt.InsetMapExtentModel.model_fields["linecolor"].annotation).validate_python(
            linecolor
        )
        self._alpha = TypeAdapter(imt.InsetMapExtentModel.model_fields["alpha"].annotation).validate_python(alpha)
        self._linewidth = TypeAdapter(imt.InsetMapExtentModel.model_fields["linewidth"].annotation).validate_python(
            linewidth
        )
        self._zorder = TypeAdapter(imt.InsetMapDetailModel.model_fields["zorder"].annotation).validate_python(zorder)

        self._kwargs = kwargs  # not validated!

    ## INTERNAL PROPERTIES ##
    # This allows for easy-updating of properties
    # Each property will have the same pair of functions
    # 1) calling the property itself returns its value (DetailIndicator.facecolor will output color)
    # 2) passing a value will update it (DetailIndicator.facecolor = color will update it)

    # to_return
    @property
    def to_return(self):
        return self._to_return

    @to_return.setter
    def to_return(self, val):
        self._to_return = TypeAdapter(imt.InsetMapDetailModel.model_fields["to_return"].annotation).validate_python(val)

    # straighten
    @property
    def straighten(self):
        return self._straighten

    @straighten.setter
    def straighten(self, val):
        self._straighten = TypeAdapter(imt.InsetMapExtentModel.model_fields["straighten"].annotation).validate_python(
            val
        )

    # pad
    @property
    def pad(self):
        return self._pad

    @pad.setter
    def pad(self, val):
        self._pad = TypeAdapter(imt.InsetMapExtentModel.model_fields["pad"].annotation).validate_python(val)

    # plot
    @property
    def plot(self):
        return self._plot

    @plot.setter
    def plot(self, val):
        self._plot = TypeAdapter(imt.InsetMapExtentModel.model_fields["plot"].annotation).validate_python(val)

    # facecolor
    @property
    def facecolor(self):
        return self._facecolor

    @facecolor.setter
    def facecolor(self, val):
        self._facecolor = TypeAdapter(imt.InsetMapExtentModel.model_fields["facecolor"].annotation).validate_python(val)

    # linecolor
    @property
    def linecolor(self):
        return self._linecolor

    @linecolor.setter
    def linecolor(self, val):
        self._linecolor = TypeAdapter(imt.InsetMapExtentModel.model_fields["linecolor"].annotation).validate_python(val)

    # alpha
    @property
    def alpha(self):
        return self._alpha

    @alpha.setter
    def alpha(self, val):
        self._alpha = TypeAdapter(imt.InsetMapExtentModel.model_fields["alpha"].annotation).validate_python(val)

    # linewidth
    @property
    def linewidth(self):
        return self._linewidth

    @linewidth.setter
    def linewidth(self, val):
        self._linewidth = TypeAdapter(imt.InsetMapExtentModel.model_fields["linewidth"].annotation).validate_python(val)

    # zorder
    @property
    def zorder(self):
        return self._zorder

    @zorder.setter
    def zorder(self, val):
        self._zorder = TypeAdapter(imt.InsetMapDetailModel.model_fields["zorder"].annotation).validate_python(val)

    # kwargs
    @property
    def kwargs(self):
        return self._kwargs

    @kwargs.setter
    def kwargs(self, val):
        if isinstance(val, dict):
            self._kwargs = self._kwargs | val
        else:
            raise ValueError("kwargs expects a dictionary, please try again")

    ## COPY FUNCTION ##
    # This is solely to get around matplotlib's restrictions around re-using an artist across multiple axes
    # Instead, you can use add_artist() like normal, but with add_artist(na.copy())
    # Thank you to the cartopy team for helping fix a bug with this!
    def copy(self):
        return copy.deepcopy(self)

    ## CREATE FUNCTION ##
    # Calling DetailIndicator.create(ax) will create an inset map with the specified parameters on the given axis
    # Note that this is different than the way NorthArrows and ScaleBars are rendered (via draw/add_artist())!
    def create(self, pax: matplotlib.axes.Axes, iax: matplotlib.axes.Axes, pcrs: Any, icrs: Any, **kwargs):

        # Can re-use the drawing function we already established, but return the object instead
        dti = indicate_detail(
            pax=pax,
            iax=iax,
            pcrs=pcrs,
            icrs=icrs,
            to_return=self._to_return,
            straighten=self._straighten,
            pad=self._pad,
            plot=self._plot,
            facecolor=self._facecolor,
            linecolor=self._linecolor,
            alpha=self._alpha,
            linewidth=self._linewidth,
            zorder=self._zorder,
            **self._kwargs,
            **kwargs,
        )

        # The indicator will be drawn automatically if plot is True
        # If we have anything to return from to_return, we will do so here
        if dti is not None:
            return dti


### DRAWING FUNCTIONS ###
# See here for doc: https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.inset_axes.html
# See here for kwargs: https://matplotlib.org/stable/api/_as_gen/mpl_toolkits.axes_grid1.inset_locator.inset_axes.html#mpl_toolkits.axes_grid1.inset_locator.inset_axes


# Function for creating an inset map, independent of the InsetMap object model
# It is intended to be an easier-to-use API than the default inset_axes
def inset_map(
    ax,
    size: str = None,
    location: imt.Location = "upper right",
    imsize: Any = None,
    pad: Any = None,
    coords: Any = None,
    transform=None,
    zorder: int = 99,
    **kwargs,
):

    ## VALIDATION ##
    kwargs_model = {
        "location": location,
        "coords": coords,
        "zorder": zorder,
        "size": size if size is not None else config.DEFAULT_SIZE,
    }
    if imsize is not None:
        kwargs_model["imsize"] = imsize
    if pad is not None:
        kwargs_model["pad"] = pad

    inset_model = imt.InsetMapInsetModel(**kwargs_model)
    _location = inset_model.location
    _imsize = inset_model.imsize
    _pad = inset_model.pad
    coords = inset_model.coords
    zorder = inset_model.zorder

    ## SET-UP ##
    # Getting the figure
    fig = ax.get_figure()

    ## SIZE ##
    # Setting the desired dimensions of the inset map
    # The default inset_axis() function does this as a fraction of the parent axis
    # But the size variable expects dimensions in inches

    # Casting imsize to width and height
    if isinstance(_imsize, (tuple, list)):
        inset_width, inset_height = _imsize
    else:
        inset_width, inset_height = _imsize, _imsize

    # Padding is expressed in inches here, unlike traditional matplotlib
    # which expresses it as a fraction of the font size
    if isinstance(_pad, (tuple, list)):
        pad_x, pad_y = _pad
    else:
        pad_x, pad_y = _pad, _pad

    ## PLACEMENT ##
    # Transforming the passed coordinates to transAxes coordinates, if they aren't already
    if coords is not None and transform is not None and transform != ax.transAxes:
        # Coords needs to be x,y
        coords = transform.transform(coords)  # Transforming the coordinates to display units
        coords = ax.transAxes.inverted().transform(coords)  # Converting back to ax.transAxes

    # Getting the current dimensions of the parent axis in inches (ignoring ticks and labels - just the axis itself)
    parent = ax.get_window_extent().transformed(fig.dpi_scale_trans.inverted())
    bounds = _place_inset((parent.width, parent.height), location, (inset_width, inset_height), (pad_x, pad_y), coords)

    ## DRAWING ##
    # Creating the new inset map with the specified height, width, and location
    # by default, inset_axes requires everything to be in ax.transAxes coordinates
    iax = ax.inset_axes(bounds, zorder=zorder, **kwargs)

    # We also set the anchor here, such that it stays fixed when any resizing takes place
    loc_anchors = {
        "upper left": "NW",
        "upper center": "N",
        "upper right": "NE",
        "center left": "W",
        "center": "C",
        "center right": "E",
        "lower left": "SW",
        "lower center": "S",
        "lower right": "SE",
    }
    iax.set_anchor(anchor=loc_anchors[location])

    # The new inset axis is returned
    return iax


# This function will display the extent/bounds of one axis on the other
# This is can be used on an inset map to show where the bounds of the parent axis lay
# or, it is called by detail_indicator to show where the bounds of an inset axis lay on the parent
# here, PAX means "plotting axis" (where the indicator is plotted)
# and BAX means "bounds axis" (where the extent is derived from)
def indicate_extent(
    pax: matplotlib.axes.Axes,
    bax: matplotlib.axes.Axes,
    pcrs: Any,
    bcrs: Any,
    to_return: None | imt.ExtentReturn = None,
    straighten: bool = True,
    pad: Any = 0.05,
    plot: bool = True,
    facecolor: Any = "red",
    linecolor: Any = "red",
    alpha: Any = 0.5,
    linewidth: Any = 1,
    zorder: int = 99,
    **kwargs,
):

    ## VALIDATION ##
    extent_model = imt.InsetMapExtentModel(
        pax=pax,
        bax=bax,
        pcrs=pcrs,
        bcrs=bcrs,
        to_return=to_return,
        straighten=straighten,
        pad=pad,
        plot=plot,
        facecolor=facecolor,
        linecolor=linecolor,
        alpha=alpha,
        linewidth=linewidth,
        zorder=zorder,
    )
    pax = extent_model.pax
    bax = extent_model.bax
    pcrs = extent_model.pcrs
    bcrs = extent_model.bcrs
    to_return = extent_model.to_return
    straighten = extent_model.straighten
    pad = extent_model.pad
    plot = extent_model.plot
    facecolor = extent_model.facecolor
    linecolor = extent_model.linecolor
    alpha = extent_model.alpha
    linewidth = extent_model.linewidth
    zorder = extent_model.zorder

    # Make sure the figure layout is calculated
    fig = pax.get_figure()
    fig.draw_without_rendering()

    extent_shape, extent_patch = _add_extent(
        pax,
        bax,
        pcrs,
        bcrs,
        straighten=straighten,
        pad=pad,
        plot=plot,
        facecolor=facecolor,
        linecolor=linecolor,
        alpha=alpha,
        linewidth=linewidth,
        zorder=zorder,
        **kwargs,
    )

    # Deciding what we need to return
    if to_return is None:
        pass
    elif to_return == "shape":
        return extent_shape
    elif to_return == "patch":
        return extent_patch
    elif to_return == "fig":
        return [
            fig.transFigure.inverted().transform(pax.transData.transform(p))
            for p in list(extent_shape.exterior.coords)[::-1]
        ]
    elif to_return == "ax":
        return [
            pax.transAxes.inverted().transform(pax.transData.transform(p))
            for p in list(extent_shape.exterior.coords)[::-1]
        ]
    else:
        pass


# Detail indicators are for when the inset map shows a zoomed-in section of the parent map
# This will also, call extent_indicator too, as the two are linked
# here, PAX means "parent axis" (where the indicator is plotted)
# and IAX means "inset axis" (which contains the detail/zoomed-in section)
def indicate_detail(
    pax: matplotlib.axes.Axes,
    iax: matplotlib.axes.Axes,
    pcrs: Any,
    icrs: Any,
    to_return: None | imt.DetailReturn = None,
    straighten: bool = True,
    pad: Any = 0.05,
    plot: bool = True,
    facecolor: Any = "none",
    linecolor: Any = "black",
    alpha: Any = 1,
    linewidth: Any = 1,
    zorder: int = 99,
    **kwargs,
):

    fig = pax.get_figure()
    fig.draw_without_rendering()

    ## VALIDATION ##
    extent_model = imt.InsetMapExtentModel(
        pax=pax,
        bax=iax,
        pcrs=pcrs,
        bcrs=icrs,
        straighten=straighten,
        pad=pad,
        plot=plot,
        facecolor=facecolor,
        linecolor=linecolor,
        alpha=alpha,
        linewidth=linewidth,
        zorder=zorder,
    )
    pax = extent_model.pax
    iax = extent_model.bax
    pcrs = extent_model.pcrs
    icrs = extent_model.bcrs
    straighten = extent_model.straighten
    pad = extent_model.pad
    plot = extent_model.plot
    facecolor = extent_model.facecolor
    alpha = extent_model.alpha
    linecolor = extent_model.linecolor
    linewidth = extent_model.linewidth
    zorder = extent_model.zorder
    to_return = TypeAdapter(imt.InsetMapDetailModel.model_fields["to_return"].annotation).validate_python(to_return)

    # Drawing the extent indicator on the main map
    extent_shape, _ = _add_extent(
        pax,
        iax,
        pcrs,
        icrs,
        straighten=straighten,
        pad=pad,
        plot=plot,
        facecolor=facecolor,
        linecolor=linecolor,
        alpha=alpha,
        linewidth=linewidth * 1.25,
        zorder=zorder,
        **kwargs,
    )

    # Deciding which corners to connect to each other
    connections = _find_connections(pax, iax, extent_shape)

    ## PLOTTING ##
    if plot == True:
        for i in range(len(connections)):
            pax.add_line(
                _ConnectorLine(pax, iax, extent_shape, i, color=linecolor, linewidth=linewidth, zorder=zorder + 1)
            )

        # Also updating the linewidth and color of the inset map itself, to match
        iax.spines[:].set_linewidth(linewidth * 1.2)  # making this slightly thicker
        iax.spines[:].set_edgecolor(linecolor)
        iax.set_zorder(zorder + 2)
        iax.spines[:].set_zorder(zorder + 2)

    # Returning as requested
    if to_return is None:
        pass
    elif to_return == "connectors" or to_return == "lines":
        return connections
    else:
        pass


### HELPING FUNCTIONS ###


# This adds the extent of one axis to another, for both indicate_extent() and indicate_detail()
# The settings have to be checked already, and the layout of the figure has to be up to date
# Returns the extent as a shape, and as the patch that is drawn
def _add_extent(pax, bax, pcrs, bcrs, straighten, pad, plot, facecolor, linecolor, alpha, linewidth, zorder, **kwargs):
    # Finding where the bounds axis is on the plotting axis
    # The limits of the bounds axis will be in its own crs
    extent_shape = _find_extent(bax.get_xlim(), bax.get_ylim(), bcrs, pcrs, pad=pad, straighten=straighten)

    # Creating the patch, even if it isn't plotted, as it can also be returned
    # Note that the alpha ONLY applies to the facecolor!
    extent_patch = matplotlib.patches.Polygon(
        list(extent_shape.exterior.coords),
        transform=pax.transData,
        facecolor=matplotlib.colors.to_rgba(facecolor, alpha=alpha),
        edgecolor=linecolor,
        linewidth=linewidth,
        zorder=zorder,
        **kwargs,
    )
    # Plotting, if desired
    if plot == True:
        pax.add_artist(extent_patch)
    return extent_shape, extent_patch


# This finds the corners to connect, based on where the inset axis and the extent are at the moment
# Everything is in pax.transAxes coordinates (0-1, as a fraction of the parent axis)
def _find_connections(pax, iax, extent_shape):
    to_parent = pax.transAxes.inverted()
    # We only need the first 4 points - the fifth is a repeated point to enforce "closure"
    corners_extent = to_parent.transform(pax.transData.transform(list(extent_shape.exterior.coords)[::-1][:4]))
    corners_inset = to_parent.transform(iax.transAxes.transform([(0, 0), (0, 1), (1, 1), (1, 0)]))
    return _connect_corners(corners_extent, corners_inset)


# One of the lines that connects an inset to its extent, which finds its position again each time it is drawn
# so that it is still correct if the figure is resized, or its layout is changed
# matplotlib's ConnectionPatch isn't used, as to reach outside of the parent axis it has to be drawn on top of everything
# in it, whatever its zorder is, see https://github.com/moss-xyz/matplotlib-map-utils/issues/32
class _ConnectorLine(matplotlib.lines.Line2D):
    def __init__(self, pax, iax, extent_shape, index, **kwargs):
        # The inset can be outside of the parent axis, so the line can't be clipped to it
        super().__init__([], [], transform=pax.transAxes, clip_on=False, **kwargs)
        self._pax = pax
        self._iax = iax
        self._extent_shape = extent_shape
        # Which of the connections this line is for, as there are two
        self._index = index
        # Otherwise, tight_layout() would shrink the parent axis to make room for the line
        self.set_in_layout(False)
        self._update_position()

    def _update_position(self):
        connections = _find_connections(self._pax, self._iax, self._extent_shape)
        # If the two now overlap, there may not be anything to connect
        points = numpy.array(connections[self._index]) if self._index < len(connections) else numpy.empty((0, 2))
        # Setting the data tells matplotlib that the figure needs to be drawn again
        # so in an interactive window, always doing so would mean that it never stops drawing
        if not numpy.array_equal(points, self.get_xydata()):
            self.set_data(points[:, 0], points[:, 1])

    def draw(self, renderer):
        self._update_position()
        super().draw(renderer)


# This is a top-level helping function
# that will return an axis with inset maps drawn for Alaska, Hawaii, DC, and/or Puerto Rico
# NOTE that as of this initial release, it assumes your map is in CRS 3857 for positioning
def inset_usa(
    ax, alaska=True, hawaii=True, dc=True, puerto_rico=True, imsize=None, pad=None, zorder: int = 99, **kwargs
):
    # This will return all of the axes we create
    to_return = []

    # Alaska and Hawaii are positioned relative to each other
    if alaska == True and hawaii == True:
        aax = inset_map(ax, location="lower left", imsize=imsize, pad=pad, zorder=zorder, **kwargs)
        to_return.append(aax)
        # Need to shift over the hawaii axis by the size of the alaska axis
        # Note that we add xmax and xmin together here, to account for the padding (xmin is the amount of padding)
        shift_right = float(aax.get_window_extent().transformed(ax.transAxes.inverted()).xmax) + float(
            aax.get_window_extent().transformed(ax.transAxes.inverted()).xmin
        )
        # also need to shift it up, by the amount of the padding (which we can crib from ymin)
        shift_up = float(aax.get_window_extent().transformed(ax.transAxes.inverted()).ymin)
        hax = inset_map(
            ax, location="lower left", imsize=imsize, pad=pad, zorder=zorder, coords=(shift_right, shift_up), **kwargs
        )
        to_return.append(hax)
    else:
        if alaska == True:
            aax = inset_map(ax, location="lower left", imsize=imsize, pad=pad, zorder=zorder, **kwargs)
            to_return.append(aax)
        if hawaii == True:
            hax = inset_map(ax, location="lower left", imsize=imsize, pad=pad, zorder=zorder, **kwargs)
            to_return.append(hax)

    # Puerto Rico is positioned off the coast of Florida
    if puerto_rico == True:
        pax = inset_map(ax, location="lower right", imsize=imsize, pad=pad, zorder=zorder, **kwargs)
        to_return.append(pax)

    # DC is off the coast of DC
    if dc == True:
        dax = inset_map(ax, location="center right", imsize=imsize, pad=pad, zorder=zorder, **kwargs)
        to_return.append(dax)

    # Finally, returning everything
    return to_return
