############################################################
# test_typed_dicts.py checks that the settings suggested by
# editors are the same as the ones that are accepted
############################################################

import importlib.util
import pathlib

SCRIPT = pathlib.Path(__file__).parents[1] / "tools" / "generate_typed_dicts.py"


def test_typed_dicts_are_up_to_date():
    # tools/ isn't part of the package, so it has to be imported by its location
    spec = importlib.util.spec_from_file_location("generate_typed_dicts", SCRIPT)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    assert script.OUTPUT.read_text(encoding="utf-8") == script.generate(), (
        "A setting has changed: run `python tools/generate_typed_dicts.py` to update typed_dicts.py"
    )
