############################################################
# generate_typed_dicts.py writes matplotlib_map_utils/validation/typed_dicts.py
# from the pydantic models, so that each setting only has to be defined once
#
# Run it after changing a setting in one of the models:
#   uv run --no-default-groups python tools/generate_typed_dicts.py
############################################################

import pathlib
import types
import typing

from pydantic import BeforeValidator

from matplotlib_map_utils.validation import inset_map, north_arrow, scale_bar, shared

OUTPUT = pathlib.Path(__file__).parents[1] / "matplotlib_map_utils" / "validation" / "typed_dicts.py"

# The settings that are passed as dictionaries, which are the only ones that need this to be suggested by editors
MODELS = [
    north_arrow.NorthArrowBaseModel,
    north_arrow.NorthArrowFancyModel,
    north_arrow.NorthArrowLabelModel,
    north_arrow.NorthArrowShadowModel,
    north_arrow.NorthArrowPackModel,
    north_arrow.NorthArrowAobModel,
    north_arrow.NorthArrowRotationModel,
    scale_bar.ScaleBarBarModel,
    scale_bar.ScaleBarLabelsModel,
    scale_bar.ScaleBarUnitsModel,
    scale_bar.ScaleBarTextModel,
    scale_bar.ScaleBarAobModel,
    inset_map.InsetMapPlotModel,
]

# The lists of allowed values, such as LabelStyle, which are imported by name instead of being repeated
LITERALS = {v: k for k, v in vars(shared).items() if typing.get_origin(v) is typing.Literal}

# Types with their own check accept more than their annotation says (such as a list for an array), so they are Any
# unless they are listed here
CHECKED = {shared.MatplotlibFontsize: ["float", "int", "str"]}

HEADER = """############################################################
# validation/typed_dicts.py lets editors suggest the settings
# (and their values) in dictionaries such as bar={"unit": "km"}
#
# DO NOT EDIT: this is written by tools/generate_typed_dicts.py,
# based on the models in the other files in this folder
############################################################

# These are never used to check anything: that is what the models are for
# total=False means that every key is optional, as only the ones being changed are needed

from typing import Any, TypedDict
"""


# Returns the different types that an annotation allows, as they should be written
def describe(annotation) -> list[str]:
    if annotation in CHECKED:
        return CHECKED[annotation]
    if annotation in LITERALS:
        return [LITERALS[annotation]]
    if annotation is typing.Any:
        return ["Any"]
    if annotation is type(None):
        return ["None"]
    origin, arguments = typing.get_origin(annotation), typing.get_args(annotation)
    if origin is typing.Annotated:
        has_check = any(isinstance(a, BeforeValidator) for a in arguments[1:])
        return ["Any"] if has_check else describe(arguments[0])
    if origin in (typing.Union, types.UnionType):
        found = [name for a in arguments for name in describe(a)]
        # Any already includes everything else
        return ["Any"] if "Any" in found else list(dict.fromkeys(found))
    if origin in (list, tuple, dict):
        contents = ", ".join("..." if a is Ellipsis else " | ".join(describe(a)) for a in arguments)
        return [f"{origin.__name__}[{contents}]"]
    if isinstance(annotation, type) and annotation.__module__ == "builtins":
        return [annotation.__name__]
    raise TypeError(f"Unable to describe {annotation}: add it to CHECKED in {pathlib.Path(__file__).name}")


def generate() -> str:
    used = set()
    classes = []
    for model in MODELS:
        lines = [f"class {model.__name__.removesuffix('Model')}Dict(TypedDict, total=False):"]
        # Not model_fields, as pydantic takes the types in those apart
        hints = typing.get_type_hints(model, include_extras=True)
        for name in model.model_fields:
            names = describe(hints[name])
            used.update(set(names) & set(LITERALS.values()))
            lines.append(f"    {name}: {' | '.join(names)}")
        classes.append("\n".join(lines))
    # The same order as Ruff, which would otherwise change the file
    imports = "\n".join(f"    {name}," for name in sorted(used, key=str.lower))
    return HEADER + f"\nfrom .shared import (\n{imports}\n)\n\n\n" + "\n\n\n".join(classes) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(generate(), encoding="utf-8", newline="\n")
    print(f"Updated {OUTPUT}")
