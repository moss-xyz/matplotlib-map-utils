import textwrap
import pygris
import geopandas
import pyproj
import shapely
import PIL.Image
import contextily
import matplotlib.pyplot
import matplotlib.patheffects
from matplotlib_map_utils.core import north_arrow, scale_bar, ScaleBar, inset_map, indicate_detail, indicate_extent, dual_bars
from matplotlib_map_utils.utils import USA

# This is just a function to create a new, blank map with matplotlib, with our default settings
def new_map(rows=1, cols=1, figsize=(5,5), dpi=150, ticks=False):
    # Creating the plot(s)
    fig, ax = matplotlib.pyplot.subplots(rows,cols, figsize=figsize, dpi=dpi)
    # Turning off the x and y axis ticks
    if ticks==False:
        if rows > 1 or cols > 1:
            for a in ax.flatten():
                a.set_xticks([])
                a.set_yticks([])
        else:
            ax.set_xticks([])
            ax.set_yticks([])
    # Returning the fig and ax
    return fig, ax

# states = pygris.states(cb=True, year=2022, cache=False).to_crs(3857)
states = geopandas.read_file("../../../matplotlib_map_utils/scratch/states.gpkg").to_crs(3857)
usa = USA()
contiguous = states.query(f"GEOID in {usa.filter_contiguous(True)}")
georgia = states.query(f"GEOID == '{usa.filter_abbr("GA")}'")

# Making a map of Georgia
fig, ax = new_map(figsize=(10,10), dpi=200)
georgia.buffer(75000).plot(ax=ax, facecolor="none", edgecolor="none") # this helps us "zoom out" a bit
georgia.plot(ax=ax, edgecolor="black", facecolor="none")

# Creating an inset map and extent indicator for the USA
cax = inset_map(ax, location="lower right", imsize=1.75, pad=0.1, xticks=[], yticks=[])
contiguous.plot(ax=cax, facecolor="none", edgecolor="black", linewidth=0.5)
indicate_extent(cax, ax, 3857, 3857)

# Creating an inset map and detail indicator for Atlanta, GA
atl_centroid = shapely.Point(pyproj.Transformer.from_crs(4326, 3857, always_xy=True).transform(-84.40123859860549, 33.75203795433787))
atl_buffer = atl_centroid.buffer(20000)
aax = inset_map(ax, location="upper right", imsize=1.75, pad=0.25, xticks=[], yticks=[])
geopandas.GeoSeries(atl_buffer).plot(ax=aax, facecolor="none", edgecolor="none")
indicate_detail(ax, aax, 3857, 3857, linecolor="cornflowerblue")

# Creating a north arrow
na = north_arrow(ax=ax, location="upper left", scale=0.5, rotation={"degrees":0})

# Creating a scale bar
# sb = scale_bar(ax=ax, style="boxes", location="lower left", bar={"length":2, "projection":3857}, text={"fontsize":8})
db = dual_bars(ax=ax, style="boxes", location="lower left", 
               bar={"rotation":0, "reverse":False, "projection":3857}, 
							 text={"fontsize": 8}, units={"loc":"text"}, sep=1.5)

# Adding place names ourselves, as the text in a basemap is part of its image, and is blurry or tiny once resized
def add_places(ax, places, fontsize):
    to_map = pyproj.Transformer.from_crs(4326, 3857, always_xy=True)
    for name, (lat, lon) in places.items():
        xy = to_map.transform(lon, lat)
        ax.plot(*xy, "o", color="#555555", markersize=fontsize/3, scalex=False, scaley=False)
        ax.annotate(name, xy, xytext=(0, fontsize/3), textcoords="offset points", ha="center", va="bottom", fontsize=fontsize, color="#444444",
                    path_effects=[matplotlib.patheffects.withStroke(linewidth=2, foreground="white")])

add_places(ax, {
    "Albany": (31.58, -84.16), "Athens": (33.96, -83.38), "Augusta": (33.47, -81.97), "Brunswick": (31.15, -81.49),
    "Chattanooga": (35.05, -85.31), "Columbus": (32.46, -84.99), "Dothan": (31.22, -85.39), "Greenville": (34.85, -82.40),
    "Macon": (32.84, -83.63), "Savannah": (32.08, -81.09), "Tallahassee": (30.44, -84.28), "Valdosta": (30.83, -83.28),
}, fontsize=8)
add_places(aax, {"Atlanta": (33.75, -84.39), "Decatur": (33.77, -84.30), "East Point": (33.68, -84.44), "Smyrna": (33.88, -84.51)}, fontsize=6)

# Adding contextily basemaps
# This one doesn't need an API key (CARTO's now do), and has no labels of its own
# zoom_adjust gets more detailed tiles than contextily would choose, so that they are shrunk to fit instead of stretched
# Except for Atlanta, as the more detailed tiles don't exist there
basemap = contextily.providers.Esri.OceanBasemap
for a, zoom_adjust in ((ax, 1), (cax, 1), (aax, -1)):
    contextily.add_basemap(a, attribution="", source=basemap, zoom_adjust=zoom_adjust, interpolation="antialiased")
# The credit is added separately, as contextily would place it underneath the scale bar
ax.text(0.71, 0.007, textwrap.fill(basemap["attribution"], 60), transform=ax.transAxes, ha="right", va="bottom", fontsize=5, color="#444444")

matplotlib.pyplot.savefig("./bigmap_w_elements.png", bbox_inches="tight")
# Limiting the image to 256 colours, as it is otherwise 3.7 MB, which is slow to load on the home page
# The default method turns the red extent indicator brown, as it is such a small part of the image
image = PIL.Image.open("./bigmap_w_elements.png").convert("RGB")
image = image.quantize(256, method=PIL.Image.Quantize.MAXCOVERAGE, kmeans=3, dither=PIL.Image.Dither.NONE)
image.save("./bigmap_w_elements.png", optimize=True)
