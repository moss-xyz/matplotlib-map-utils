############################################################
# layout/inset_map.py works out where insets and their
# indicators go, as numbers. It doesn't draw anything,
# so it can be tested without making a map
############################################################

### IMPORTING PACKAGES ###

# Math packages
import numpy

# Geo packages
import pyproj
import shapely

### FUNCTIONS ###


# This function calculates where an inset map goes on its parent
# parent, size, and pad are all (x, y) in inches, and coords is a fraction of the parent axis
# Returns the left, bottom, width, and height, which are also a fraction of the parent axis
def _place_inset(parent, location, size, pad, coords=None) -> list[float]:
    # Location is a word for each direction, except for "center", which is both
    vertical, horizontal = ("center", "center") if location == "center" else location.split(" ")
    placed = []
    for i, side in enumerate([horizontal, vertical]):
        # Expressing everything as a fraction of the parent
        length = size[i] / parent[i]
        gap = pad[i] / parent[i]
        if coords is None:
            # Padding isn't needed in a direction that the inset is centered in, as it isn't next to an edge
            start = {"center": (1 - length) / 2, "left": gap, "lower": gap}.get(side, 1 - (length + gap))
        else:
            # NOTE: in this case, padding is ignored!
            # The coordinates are for whichever corner (or edge) of the inset that location refers to
            start = coords[i] - {"center": length / 2, "left": 0, "lower": 0}.get(side, length)
        placed.append((start, length))
    (x, width), (y, height) = placed
    return [x, y, width, height]


# This function converts the limits of one map to a shape that can be drawn on another
def _find_extent(xlim, ylim, crs, to_crs, pad=0, straighten=True) -> shapely.Polygon:
    ymin, ymax = ylim
    xmin, xmax = xlim
    # Buffering the points, if desired
    # Note that this is treated as a percentage increase/decrease!
    pad_data = min(abs(ymax - ymin), abs(xmax - xmin)) * pad

    # In the order of lower-left, upper-left, upper-right, lower-right
    corners = [
        (xmin - pad_data, ymin - pad_data),
        (xmin - pad_data, ymax + pad_data),
        (xmax + pad_data, ymax + pad_data),
        (xmax + pad_data, ymin - pad_data),
    ]
    transformer = pyproj.Transformer.from_crs(crs, to_crs, always_xy=True)
    shape = shapely.Polygon(numpy.array([transformer.transform(x, y) for x, y in corners]))

    # Straightening the points if desired
    return shapely.envelope(shape) if straighten == True else shape


# This decides which corners of the extent and the inset should be connected by indicate_detail,
# so that the lines never cut through either box
# Returns a list of [extent corner, inset corner] pairs
def _connect_corners(corners_extent, corners_inset):
    extent = [tuple(c) for c in corners_extent]
    inset = [tuple(c) for c in corners_inset]

    # If the boxes are next to each other (axis 0) or above each other (axis 1), connect the edges that face each other
    for axis, other in [(0, 1), (1, 0)]:
        by_axis = [sorted(box, key=lambda c: c[axis]) for box in (extent, inset)]
        by_other = [sorted(c[other] for c in box) for box in (extent, inset)]
        lines_up = by_other[0][0] <= by_other[1][-1] and by_other[1][0] <= by_other[0][-1]
        if lines_up and by_axis[0][0][axis] > by_axis[1][-1][axis]:
            facing = by_axis[0][:2], by_axis[1][-2:]
        elif lines_up and by_axis[0][-1][axis] < by_axis[1][0][axis]:
            facing = by_axis[0][-2:], by_axis[1][:2]
        else:
            continue
        return [list(pair) for pair in zip(*(sorted(edge, key=lambda c: c[other]) for edge in facing))]

    # Otherwise they are diagonal: draw the convex hull around both boxes,
    # and use the two edges of it that go from one box to the other
    hull = list(shapely.MultiPoint(extent + inset).convex_hull.exterior.coords)
    connections = []
    for start, end in zip(hull, hull[1:]):
        if (start in extent) != (end in extent):
            connections.append([start, end] if start in extent else [end, start])

    # If the boxes overlap there can be more than two, or none (if one is inside of the other)
    # There is no good way to connect those, so no lines are drawn
    return connections if len(connections) == 2 else []
