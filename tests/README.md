# Tests

```
uv run --no-default-groups --group test --with "matplotlib>=3.11" pytest
```

If you already have the `dev` group installed, `pytest` is all you need (though the image tests are skipped if your matplotlib is older than 3.11). No geodata or internet connection is required.

## What is covered

| File | Covers |
| :--- | :--- |
| `test_scale_bar.py` | Appearance, measuring (length, units, projections), segment labels, `dual_bars()` |
| `test_north_arrow.py` | Appearance, and that the arrow points to true north (checked against `pyproj`) |
| `test_inset_map.py` | Placement and size, extent and detail indicators, `inset_usa()` |
| `test_layout.py` | The calculations for where everything goes, as numbers, without drawing anything |
| `test_arguments.py` | That arguments are in the same order everywhere, and invalid sizes raise an error |
| `test_options.py` | That every option in every component changes the drawing when it is changed on its own |
| `test_properties.py` | That changing a setting on an existing object does the same as setting it from the start, and that copies work |
| `test_typed_dicts.py` | That the autocomplete for editors matches the settings that are accepted |
| `test_usa.py` | The `USA` filtering utility |

`test_options.py` fails if an option is added without a test: add it to `OPTIONS`, along with a value that should look different to the default.

## Image tests

Tests named `test_image` compare what is drawn to the images in `baseline/`. When one fails, the new image and a `-failed-diff.png` are saved in `output/` (which is not committed).

If you *meant* to change how something looks, update the baselines, **look at each changed image**, and mention the change in your pull request:

```
pytest -k image --update-baselines
git diff --stat tests/baseline
```

**Matplotlib version:** baselines have to be made with matplotlib 3.11 or newer. That version changed how text is drawn, which moves most elements by a pixel, so the image tests are skipped on older ones. Everything else still runs.

**Tolerance:** the images are identical (a difference of 0) on Windows and Linux with matplotlib 3.11.2. The smallest deliberate change tried, removing the shadow from an extra-small arrow, had a difference of 1.0. The tolerance of 0.5 sits between the two.

## Checks on GitHub

`.github/workflows/tests.yml` runs these on every pull request, every push to `main`, and before a release is published:

- `ruff check` and `ruff format --check`. To fix most problems yourself, run `ruff check --fix` and then `ruff format`. The version of Ruff is pinned in `pyproject.toml`.
- The tests, on every supported version of Python, on Windows, and with the oldest supported version of each dependency (where the image tests are skipped, as above). If an image test fails, the new images can be downloaded from the bottom of the run's summary page.
- A build of the documentation.

The last job, `all-checks`, passes only if all of these do. It has to pass before a pull request can be merged, so add any new job to its `needs`.

## Known bugs

Tests marked `xfail` describe the *correct* behaviour for a bug that hasn't been fixed yet. They are strict: once the bug is fixed the test will fail until the marker is removed, so the fix can't go unnoticed.
