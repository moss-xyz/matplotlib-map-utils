############################################################
# shared.py contains the drawing code that is used by
# both the north arrow and the scale bar
############################################################

import matplotlib.offsetbox

from ..validation.shared import _del_keys


# Both elements are placed on the map in an AnchoredOffsetbox, which keeps them in the right spot
# child is the artist to go inside of it, and aob is the (already checked) settings for the box
def _create_box(child, location: str, aob: dict, zorder) -> matplotlib.offsetbox.AnchoredOffsetbox:
    # These are applied to the patch of the box instead, after it is created
    kwargs = _del_keys(aob, ["facecolor", "edgecolor", "alpha"])
    # prop has to be a dictionary: if it is a string, matplotlib reads it as the name of a font, not a size
    if kwargs["prop"] is not None:
        kwargs["prop"] = {"size": kwargs["prop"]}
    box = matplotlib.offsetbox.AnchoredOffsetbox(loc=location, child=child, **kwargs)
    # The box is hidden by default, so it has to be shown if any of these are set
    if aob["facecolor"] is not None:
        box.patch.set_facecolor(aob["facecolor"])
        box.patch.set_visible(True)
    if aob["edgecolor"] is not None:
        box.patch.set_edgecolor(aob["edgecolor"])
        box.patch.set_visible(True)
    if aob["alpha"]:
        box.patch.set_alpha(aob["alpha"])
        box.patch.set_visible(True)
    box.set_zorder(zorder)
    return box
