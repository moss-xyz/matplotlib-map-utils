############################################################
# layout/north_arrow.py works out the angle of the arrow,
# as a number. It doesn't draw anything, so it can be
# tested without making a map
############################################################

### IMPORTING PACKAGES ###

# Default packages
import math
import warnings

# Geo packages
import cartopy

# Math packages
import numpy
import pyproj

### FUNCTIONS ###


# This function calculates which way is north, in degrees anti-clockwise from the top of the map
# It uses 2 pieces of information: the CRS, and the (x, y) coordinates of the reference point, in that CRS
# This code is 100% inspired by EOMaps, who also answered my questions about the inner workings of their equiavlent functions
def _find_north(crs, reference_point) -> float:
    ## CONVERTING TO GEODETIC COORDINATES ##
    # Initializing a CRS, so we can transform between coordinate systems appropriately
    if type(crs) == pyproj.CRS:
        og_proj = cartopy.crs.CRS(crs)
    else:
        try:
            og_proj = cartopy.crs.CRS(pyproj.CRS(crs))
        except Exception as err:
            raise Exception("Invalid CRS Supplied") from err
    # Converting to the geodetic version of the CRS supplied
    gd_proj = og_proj.as_geodetic()
    # For a rotated pole that is still rotated, so north would always be up: this gets the CRS it was rotated from
    # see https://github.com/moss-xyz/matplotlib-map-utils/issues/67
    if gd_proj.is_derived:
        gd_proj = cartopy.crs.CRS(gd_proj.source_crs)
    # Converting reference point to the geodetic system
    reference_point_gd = gd_proj.transform_point(reference_point[0], reference_point[1], og_proj)
    # Converting the coordinates BACK to the original system
    reference_point = og_proj.transform_point(reference_point_gd[0], reference_point_gd[1], gd_proj)
    # And adding an offset to find "north", relative to that
    north_point = og_proj.transform_point(reference_point_gd[0], reference_point_gd[1] + 0.01, gd_proj)

    ## CALCULATING THE ANGLE ##
    # numpy.arctan2 wants coordinates in (y,x) because it flips them when doing the calculation
    # i.e. the angle found is between the line segment ((0,0), (1,0)) and ((0,0), (b,a)) when calling numpy.arctan2(a,b)
    try:
        rad = -1 * numpy.arctan2(north_point[0] - reference_point[0], north_point[1] - reference_point[1])
    except Exception:
        warnings.warn("Unable to calculate rotation of arrow, setting to 0 degrees")
        rad = 0
    # Converting radians to degrees
    deg = math.degrees(rad)

    # Returning the degree number
    return deg
