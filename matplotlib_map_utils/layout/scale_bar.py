############################################################
# layout/scale_bar.py works out the size and position of
# every part of a scale bar, as numbers. It doesn't draw
# anything, so it can be tested without making a map
############################################################

### IMPORTING PACKAGES ###

# Default packages
import math
import warnings
from dataclasses import dataclass, field

# Geo packages
import pyproj
from great_circle_calculator.great_circle_calculator import distance_between_points

# The information contained in our helper scripts (validation and defaults)
from ..validation import scale_bar as sbt

### CLASSES ###


# Everything we need to know about the map that the bar is for
@dataclass
class AxisSize:
    # In inches
    width: float
    height: float
    # In the units of the map
    xlim: tuple[float, float]
    ylim: tuple[float, float]
    dpi: float


# A piece of text, and the invisible box that it goes in. All of these are in points
# Many of the boxes are empty (the text is None), and only there to keep the others in the right place
@dataclass
class TextLayout:
    text: str | None
    width: float
    height: float
    # Where the text goes, from the bottom-left corner of the box
    x: float
    y: float
    ha: str


# Everything is listed in order from zero to max: if reverse is True, that is applied when it is drawn
@dataclass
class BarLayout:
    # The number at the end of the bar
    max: float
    # These are in inches
    length: float
    # These are in points
    height: float
    # The gap to leave before the bar starts, to line it up with the middle of the first label. None if it isn't needed
    spacer: float | None
    labels: list[TextLayout]
    units: TextLayout | None
    # The width of each box in points, if the style is boxes
    boxes: list[float] = field(default_factory=list)
    # The (position along the bar, bottom, top) of each tick in inches, if the style is ticks
    ticks: list[tuple[float, float, float]] = field(default_factory=list)


### FUNCTIONS ###


# This is the main function, which uses all of the others
# The settings need to have been checked already, and any font sizes converted to a number
def _layout_bar(axis: AxisSize, style, bar, units, labels) -> BarLayout:
    # Getting the config for the bar (length, text, divs, etc.)
    bar_max, bar_length, units_label, major_div, minor_div = _config_bar(axis, bar)
    # Overwriting the units label, if needed
    if units["label"] is not None:
        units_label = units["label"]

    # Getting the config for the segments (width, label, etc.)
    segments = _config_seg(
        bar_max,
        bar_length / major_div,
        major_div,
        minor_div,
        bar["minor_type"],
        labels["style"],
        labels["labels"],
        labels["format"],
        labels["format_int"],
    )

    # We call this "major" because we use the major divisions as the base for other calculations
    major_width = (bar_length / major_div) * 72
    # When this is true there is only one label, for the whole bar
    only_label = labels["style"] == "last_only" and major_div == 1 and minor_div <= 1

    layout = BarLayout(
        max=bar_max,
        length=bar_length,
        height=bar["height"] * 72,
        spacer=None if only_label else major_width / minor_div / 2,
        labels=_layout_labels(
            segments, labels, only_label, bar["reverse"], units_label if units["loc"] == "text" else None
        ),
        units=_layout_units(units, units_label, major_width, bar["reverse"]),
    )
    if style == "boxes":
        # Note we drop the last segment - that is purely for the max value of the bar, which we don't represent with a segment, but does have a label
        layout.boxes = [s["width"] for s in segments[:-1] if s["type"] != "spacer"]
        # The edge case where the only segment is the last one
        if len(layout.boxes) == 0:
            layout.boxes = [segments[0]["width"]]
    elif style == "ticks":
        layout.ticks = _layout_ticks(segments, bar_max, bar_length, bar["height"], bar["minor_frac"], bar["tick_loc"])
    return layout


# Each label is centred on its division, in a box that is as wide as the segment
def _layout_labels(segments, labels, only_label, reverse, units_label) -> list[TextLayout]:
    # If the user wants the units label to appear alongside the text, we will append it here
    if units_label is not None:
        if segments[-1]["label"] is not None:
            # Not +=, as the label is still a number if labels["format"] is empty
            segments[-1]["label"] = f"{segments[-1]['label']} {units_label}"
        else:
            segments[-1]["label"] = units_label

    if labels["style"] == "last_only" and not only_label:
        ha = "left" if reverse == True else "right"
    else:
        ha = "center"
    height = labels["fontsize"] + labels["stroke_width"] * 2
    return [
        TextLayout(s["label"], s["length"], height, x=s["length"] / 2, y=labels["stroke_width"], ha=ha)
        for s in segments
    ]


# If the units are next to a label then they are a part of it, so there is nothing to do here
def _layout_units(units, units_label, major_width, reverse) -> TextLayout | None:
    height = units["fontsize"] + units["stroke_width"] * 2
    # At the end of the bar, half of a letter away from it
    if units["loc"] == "bar":
        gap = units["fontsize"] / 2
        # If we're reversing everything, need the text to appear on the other side
        x, ha = (major_width - gap, "right") if reverse == True else (gap, "left")
        return TextLayout(units_label, major_width, height, x, height / 2, ha)
    # On the opposite side of the bar to the labels
    elif units["loc"] == "opposite":
        x, ha = (major_width / 2, "left") if reverse == True else (major_width, "right")
        return TextLayout(units_label, major_width * 1.5, height, x, height / 2, ha)
    return None


# Each tick is relative to y=0, which is where the horizontal line will be drawn
def _layout_ticks(segments, bar_max, bar_length, height, minor_frac, tick_loc) -> list[tuple[float, float, float]]:
    # The bottom and top, as a fraction of the height of the tick
    bottom, top = {"below": (-1, 0), "middle": (-0.5, 0.5)}.get(tick_loc, (0, 1))
    heights = {"major": height, "minor": height * minor_frac}
    return [
        (s["value"] / bar_max * bar_length, bottom * heights[s["type"]], top * heights[s["type"]])
        for s in segments
        if s["type"] != "spacer"
    ]


# This function handles the configuration steps
# (i.e. calculating the length of the bar, its divisions, etc.)
# that are shared across all the different scale bars
def _config_bar(axis: AxisSize, bar):

    ## ROTATION ##
    # Calculating if the rotation is vertical or horizontal
    bar_vertical = _config_bar_vert(bar["rotation"])

    ## DIM ##
    # Finding the size of the axis in inches
    # The size of the axis in the units requested by the user
    # and determining the appropriate units label to use
    ax_inches, ax_units, units_label = _config_bar_dim(axis, bar_vertical, bar["projection"], bar["unit"])

    ## LENGTH ##
    # Finding the size of the bar in inches
    # and the size of the bar in the units requested by the user
    # and the optimal major and minor bar divisions
    bar_max, bar_length, bar_major_div, bar_minor_div = _config_bar_length(
        bar["max"], bar["length"], bar["major_mult"], bar["major_div"], ax_inches, ax_units, bar["projection"]
    )

    ## DIVISIONS ##
    # We've done most of the work here - just need to see if we want a minor div or not
    # If one is provided, override what we calculated above
    if bar["minor_div"] is not None:
        if bar["minor_div"] <= 1:
            bar_minor_div = 1
        else:
            bar_minor_div = bar["minor_div"]
    # Alternatively, if minor_type is "none", then we need to set to 1
    if bar["minor_type"] == "none":
        bar_minor_div = 1

    # Returning everything
    return bar_max, bar_length, units_label, bar_major_div, bar_minor_div


# A small function for calculating the number of 90 degree rotations that are being applied
# So we know if the bar is in a vertical or a horizontal rotation
def _config_bar_vert(degrees):
    # Figuring out how many quarter turns the rotation value is approximately
    quarters = int(round(degrees / 90, 0))

    # EVEN quarter turns (0, 180, 360, -180) are considered horizontal
    # ODD quarter turns (90, 270, -90, -270) are considered vertical
    if quarters % 2 == 0:
        bar_vertical = False
    else:
        bar_vertical = True

    return bar_vertical


# This function determines the dimensions of the relevant axis, in the user's desired units
def _config_bar_dim(axis: AxisSize, bar_vertical, bar_projection, bar_unit):

    # First, finding the dimensions of the axis and the limits
    # Vertical scale bars are oriented against the y-axis (height)
    if bar_vertical == True:
        ax_inches = axis.height
        min_lim, max_lim = axis.ylim
    # Horizontal scale bars are oriented against the x-axis (width)
    else:
        ax_inches = axis.width
        min_lim, max_lim = axis.xlim
    # This calculates the range from max to min on the axis of interest
    ax_range = abs(max_lim - min_lim)

    # If the user is using one of the custom overrides, we can stop here, basically
    if sbt._is_custom_projection(bar_projection):
        # Enforcing an empty units label here
        units_label = ""
        if bar_unit is not None:
            warnings.warn(
                f"When bar['projection'] is set to '{bar_projection}', bar['unit'] will be ignored; you can set a custom label for the bar via the units argument, see documentation for details."
            )
        # If we're in pixels, just need to re-multiply ax_inches back out by the dpi
        if bar_projection in ["px", "pixel", "pixels"]:
            ax_units = ax_inches * axis.dpi
        # If we're in points, need to multiply by 72
        elif bar_projection in ["pt", "point", "points"]:
            ax_units = ax_inches * 72
        # If we're using the axis, then we can just use that directly!
        elif bar_projection in ["dx", "custom", "axis"]:
            ax_units = ax_range

    # Otherwise, we have more work to do!
    else:
        # Capturing the unit from the projection
        # (We use bar_vertical to index; 0 is for east-west axis, 1 is for north-south)
        units_proj = pyproj.CRS(bar_projection).axis_info[bar_vertical].unit_name
        # If the provided units are in degrees, we will convert ax_range to meters first
        if units_proj == "degree":
            warnings.warn(
                f"Provided CRS {bar_projection} uses degrees. An attempt will be made at conversion, but there will be accuracy issues: it is recommended that you use a projected CRS instead."
            )
            ax_range = _measure_degrees(axis.xlim, axis.ylim, bar_vertical)
            # Setting units_proj to meters now
            units_proj = "m"

        # If a projected CRS is provided instead...
        else:
            # Standardizing the projection unit
            try:
                units_proj = sbt.units_standard[units_proj]
            except Exception:
                warnings.warn(
                    f"Units for specified projection ({units_proj}) are considered invalid; please use a different projection that conforms to an expected unit value (such as US survey feet or metres)"
                )
                return None

        # Standardizing the units specified by the user
        # This means we will also handle conversion if necessary
        try:
            units_user = sbt.units_standard.get(bar_unit)
        except Exception:
            warnings.warn(
                f"Desired output units selected by user ({bar_unit}) are considered invalid; please use one of the units specified in the units_standard dictionary in defaults.py"
            )
            units_user = None

        # Converting
        # First, the case where the user doesn't provide any units
        # In this instance, we just use the units from the projection
        if units_user is None:
            units_label = units_proj
            # If necessary, scaling "small" units to "large" units
            # Meters to km
            if units_proj == "m" and ax_range > (1000 * 5):
                ax_units = ax_range / 1000
                units_label = "km"
            # Feet to mi
            elif units_proj == "ft" and ax_range > (5280 * 5):
                ax_units = ax_range / 5280
                units_label = "mi"
            # Otherwise, if no scaling is necessary...
            else:
                ax_units = ax_range

        # Otherwise, if the user supplied a unit of some sort, then handle conversion
        else:
            units_label = units_user
            # We only need to do so if the units are different, however!
            if units_user != units_proj:
                # This works by finding the ratios between the two units, using meters as the base
                ax_units = ax_range * (sbt.convert_dict[units_proj] / sbt.convert_dict[units_user])
            # Otherwise, if the units are the same
            else:
                ax_units = ax_range

    return ax_inches, ax_units, units_label


# This function finds the width (or height) in metres of a map that is in degrees
# It follows the line of latitude in the middle of the map, as the shortest line between the two edges can go the other
# way around the globe, see https://github.com/moss-xyz/matplotlib-map-utils/issues/66
def _measure_degrees(xlim, ylim, bar_vertical) -> float:
    latitude = (ylim[0] + ylim[1]) / 2
    # Limits can go past the edge of the world, because of margins or crossing the 180 degree meridian
    # but if they are this far past it, then the map isn't in degrees
    if abs(latitude) >= 90 or max(map(abs, ylim)) > 180 or max(map(abs, xlim)) > 720:
        raise ValueError(
            f"bar['projection'] uses degrees, but the limits of the map (x: {xlim[0]:g} to {xlim[1]:g}, y: {ylim[0]:g} to {ylim[1]:g}) can't be in degrees: please set it to the projection that the map is in"
        )
    # A degree of latitude is the same length everywhere, but one of longitude gets shorter towards the poles
    one_degree = distance_between_points((0, 0), (0, 1))
    if bar_vertical == True:
        return abs(ylim[1] - ylim[0]) * one_degree
    return abs(xlim[1] - xlim[0]) * one_degree * math.cos(math.radians(latitude))


# This function calculates the optimal length of the entire bar in inches and the user's units
def _config_bar_length(bar_max, bar_length, bar_major_mult, bar_major_div, ax_inches, ax_units, bar_projection):

    # First checking that the user is providing valid values
    if bar_length is not None and bar_max is not None:
        warnings.warn(
            "Both bar['max'] and bar['length'] are provided; bar['length'] will be ignored. Please reference the documentation to understand why both may not be set at the same time."
        )
    elif (bar_max is not None or bar_length is not None) and bar_major_mult is not None:
        warnings.warn(
            "Either bar['max'] or bar['length'] are provided, along with bar['major_mult']; bar['major_mult'] will be ignored. Please reference the documentation to understand why both may not be set at the same time."
        )
    elif bar_length is not None and bar_major_div is not None:
        warnings.warn(
            "Both bar['length'] and bar['major_div'] are provided; bar['major_div'] will be ignored, and instead an optimal value will be calculated. Please reference the documentation to understand why both may not be set at the same time."
        )
    elif bar_length is not None and bar_length > ax_inches:
        warnings.warn(
            f"Provided bar length ({bar_length}) is greater than the axis length ({ax_inches} inches); setting bar length to default (25% of axis length)."
        )
        bar_length = 0.25
    elif sbt._is_custom_projection(bar_projection) and bar_length is not None:
        warnings.warn(
            f"Providing a bar length is incompatible with a bar['projection'] value of ${bar_projection}, please use either bar['max'] or bar['major_mult'] instead."
        )
    elif bar_major_mult is not None and bar_major_div is None:
        warnings.warn(
            "bar['major_div'] must be supplied alongside bar['major_mult']. Reverting to default behavior (bar['length'] = 0.25)."
        )
        bar_length = 0.25
    elif bar_major_div is not None and bar_max is None and bar_length is None and bar_major_mult is None:
        warnings.warn(
            "bar['major_div'] must be supplied alongside either bar['max'] or bar['major_mult']. Reverting to default behavior (bar['length'] = 0.25)."
        )
        bar_length = 0.25

    # Then, seeing if we need to use the default behavior (if everything is none)
    if bar_max is None and bar_length is None and bar_major_mult is None and bar_major_div is None:
        bar_length = 0.25

    # Deriving the length of the bar
    # First, with bar_max, if provided - it is the length of the bar in UNITS
    if bar_max is not None:
        # Only need to update the bar_length here, then
        bar_length = ax_inches * (bar_max / ax_units)

        # If we don't have a bar_major_div, set one
        if bar_major_div is None:
            if bar_max % 3 == 0:
                bar_major_div = 3
            elif bar_max % 2 == 0:
                bar_major_div = 2
            else:
                bar_major_div = 1
        # Same for minor
        if bar_major_div % 2 == 0:
            bar_minor_div = 2
        else:
            bar_minor_div = 1

    # Otherwise, if bar_length is provided - it is the length of the bar in INCHES
    elif bar_length is not None:
        # Converting, if bar length is expressed as a fraction of the axis
        if bar_length < 1:
            bar_length = ax_inches * bar_length

        # Calculating bar_max based on this length
        bar_max = ax_units * (bar_length / ax_inches)

        # We will also optimize it, so that it rounds to a "nice" number
        # Scaling the max down to just the important digits
        for units_mag in range(0, 23):
            if bar_max / (10 ** (units_mag + 1)) > 1.5:
                units_mag += 1
            else:
                break

        # Getting a list of "optimal" numbers we want to aim for
        preferred_maxes = list(sbt.preferred_divs.keys())
        # Finding the RMS/distance between each perferred max and our actual max
        max_rms = [math.sqrt((m - (bar_max / (10**units_mag))) ** 2) for m in preferred_maxes]
        # Sorting for the "best" number
        # Sorted() works on the first item in the tuple contained in the list
        # Note that we reverse m,r and r,m here, just to keep things confusing
        sorted_breaks = [(m, r) for r, m in sorted(zip(max_rms, preferred_maxes))]

        # Saving the values
        bar_max_best = sorted_breaks[0][0]
        bar_max = bar_max_best * 10**units_mag

        # Going back and re-calculating the length (it'll be slightly more/less now)
        bar_length = ax_inches * (bar_max / ax_units)

        # And finally picking out the major div from this
        bar_major_div, bar_minor_div = sbt.preferred_divs[bar_max_best]

    # Otherwise, if BOTH bar_major_mult and bar_major_div are provided, using that
    # bar_major_mult is expressed in UNITS
    elif bar_major_div is not None and bar_major_mult is not None:
        bar_max = bar_major_mult * bar_major_div
        bar_length = ax_inches * (bar_max / ax_units)
        # And we set bar_minor_div based on major_div
        if bar_major_div % 2 == 0:
            bar_minor_div = 2
        else:
            bar_minor_div = 1

    # Generic catch to throw a warning of any other situation
    else:
        warnings.warn(
            "Error in calculating bar length, please re-check your values for bar['max'], bar['length'], bar['major_mult'], and/or bar['major_div']. If error persists when values appear correct, please file an issue on GitHub with a code sample."
        )
        return None

    # Another final check just to make sure our final calculations aren't too wonky
    if ((bar_length / ax_inches) > 0.9) or (bar_max > (ax_units * 0.9)):
        warnings.warn(
            "The auto-calculated dimensions of the bar are too large for the axis. This usually happens when the height or width of your map is ~1 to 2 miles or kilometres (depending on your selected unit). This will result in a bar close to or longer than your axis, extending beyond your frame. Consider either manually specifying a 'max' and 'major_div' value less than 2, or switching your units to feet/metres as necessary."
        )

    return bar_max, bar_length, bar_major_div, bar_minor_div


# This function handles the creation of the segments and their labels
# It is a doozy - needs to handle all the different inputs for minor_type and label_type
# The output of this function will be a list of dictionaries
# With each element in the list representing a segment with four keys:
# width (for the segment, in points), length (for the label, in points), value (numeric value in units), type (major or minor or spacer), and label (either the value (rounded if needed) or None if no label is required)
def _config_seg(bar_max, major_width, major_div, minor_div, minor_type, label_style, labels, format_str, format_int):
    segments = []
    ## SEGMENT WIDTHS ##
    # Starting with the minor boxes, if any
    # If you don't have minor divs, you only make boxes for the major divs, and you start at the zeroeth position
    if minor_div <= 1 or minor_type == "none":
        segments += [
            {"width": (major_width), "length": (major_width), "value": (d * (bar_max / major_div)), "type": "major"}
            for d in range(0, major_div + 1)
        ]
    else:
        if minor_div > 1:
            # If minor_type is first, we only need to append minor boxes for the first set of major divisions
            # (with only one major division that is all of them, which is handled below)
            if minor_type == "first" and major_div > 1:
                # Minor
                segments += [
                    {
                        "width": (major_width / minor_div),
                        "length": (major_width / minor_div),
                        "value": (d * (bar_max / major_div / minor_div)),
                        "type": "minor",
                    }
                    for d in range(0, minor_div)
                ]
                # The edge between minor and major needs to have the width of a major div, but the lenght if a minor one
                segments += [
                    {
                        "width": (major_width),
                        "length": (major_width / minor_div),
                        "value": (bar_max / major_div),
                        "type": "major",
                    }
                ]
                # After this we need to add a spacer! Otherwise our major divisions are offset
                # I figured out the ((minor_div-1)/2) part by trial and error, but it seems to work well enough for now
                segments += [
                    {
                        "width": (major_width / minor_div * ((minor_div - 1) / 2)),
                        "length": (major_width / minor_div * ((minor_div - 1) / 2)),
                        "value": -1,
                        "type": "spacer",
                        "label": None,
                    }
                ]
                # All the major divs after this are normal
                segments += [
                    {
                        "width": (major_width),
                        "length": (major_width),
                        "value": (d * (bar_max / major_div)),
                        "type": "major",
                    }
                    for d in range(2, major_div + 1)
                ]
            # If minor_type is all, we append minor boxes for every major division, and no major boxes at all
            else:
                # The minor divs that fall on what would be a major division are counted as one
                # This has to be based on the count, not the value, as rounding errors mean the values don't always match
                segments += [
                    {
                        "width": (major_width / minor_div),
                        "length": (major_width / minor_div),
                        "value": (d * bar_max / (major_div * minor_div)),
                        "type": "major" if d % minor_div == 0 else "minor",
                    }
                    for d in range(0, (minor_div * major_div) + 1)
                ]

    # For all segments, we make sure that the first and last types are set to major
    segments[0]["type"] = "major"
    segments[-1]["type"] = "major"

    # Expanding all the widths
    for s in segments:
        s["width"] = s["width"] * 72
        s["length"] = s["length"] * 72

    ## LABELS ##
    # If we only have major labels, we only need to add labels to the major segments
    if label_style == "major":
        for s in segments:
            if s["type"] == "major":
                s["label"] = s["value"]
            else:
                s["label"] = None
    # If we only have the first and last labels
    elif label_style == "first_last":
        for i, s in enumerate(segments):
            if i == 0 or i == len(segments) - 1:
                s["label"] = s["value"]
            else:
                s["label"] = None
    # If we only have the last label
    elif label_style == "last_only":
        for i, s in enumerate(segments):
            if i == len(segments) - 1:
                s["label"] = s["value"]
            else:
                s["label"] = None
        # This is a custom override when specific conditions are met
        if major_div == 1 and (minor_div == 1 or minor_div == 0):
            # We only need to keep the last segment
            segments[0] = segments[1]
            segments = segments[:1]
    # If we only have labels on the first minor segment, plus all the major segments
    elif label_style == "minor_first":
        apply_minor = True
        for s in segments:
            if s["type"] == "major":
                s["label"] = s["value"]
            elif s["type"] == "minor" and apply_minor == True:
                s["label"] = s["value"]
                apply_minor = False
            else:
                s["label"] = None
    # If we have labels on all the minor segments, plus all the major segments
    elif label_style == "minor_all":
        for s in segments:
            if s["type"] != "spacer":
                s["label"] = s["value"]

    ## CUSTOM LABELS ##
    # If custom labels are passed, we will use this to simply overwrite the labels we have already calculated
    # Note that we also check the correct number of labels are passed
    if labels is not None:
        num_labels = len([s for s in segments if s["label"] is not None])
        if num_labels < len(labels):
            warnings.warn(
                f"More labels were provided ({len(labels)}) than needed. Only the first {num_labels} will be used."
            )
        elif num_labels > len(labels):
            warnings.warn(
                f"Fewer labels were provided ({len(labels)}) than needed ({num_labels}). The last {num_labels - len(labels)} will be set to None."
            )
        labels = _expand_list(labels, num_labels, "nfill")
        # Keeping track of how many labels we have applied
        # So we can map the labels list to the list of segments with labels
        i = 0
        for s in segments:
            if s["label"] is not None:
                if labels[i] == True or isinstance(labels[i], (int, float)):
                    s["label"] = _format_numeric(labels[i], format_str, format_int)
                elif labels[i] == False or labels[i] is None:
                    s["label"] = None
                else:
                    s["label"] = labels[i]
                i += 1
    else:
        # If no custom labels are passed, we will clean up the ones we generated
        for s in segments:
            if s["label"] is None:
                pass
            else:
                s["label"] = _format_numeric(s["label"], format_str, format_int)

    # Returning everything at the end
    return segments


# A small function for expanding a list a potentially uneven number of times
# Ex. ['black','white'] -> ['black','white','black','white''black']
def _expand_list(seq: list, length: int, how="cycle", convert=True):
    if type(seq) != list and convert == True:
        seq = [seq]
    # Cycle through the shorter list and add items repetitively
    if how == "cycle":
        # To hold the expanded list
        seq_expanded = []
        # To reach the desired length
        i = 0
        # While loop to pick colors until the desired length is reached
        while i < length:
            # This cycles the selection
            pick = i % len(seq)
            # Appending the selected color to our expanded list
            seq_expanded.append(seq[pick])
            i += 1
    # Fill the list with Nones
    elif how == "nfill":
        # Copying the shorter list
        seq_expanded = seq.copy()
        # Resetting the length
        i = len(seq_expanded)
        # Filling the rest of the list with nones
        seq_expanded += [None for i in range(i, length)]
    # Returning the longer list
    return seq_expanded


# A function to format a numeric string as we desire
def _format_numeric(val, fmt, integer_override=True):
    # If the format is None, we return the string as is
    if fmt is None or fmt == "":
        return val
    # If the format is a string, we return a function that formats the string as desired
    else:
        if integer_override == True and (type(val) == int or (type(val) == float and val % 1 == 0)):
            return f"{int(val)}"
        else:
            return f"{val:{fmt}}"
