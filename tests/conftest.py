############################################################
# conftest.py contains the fixtures shared by every test
# see README.md in this folder for how to run and update them
############################################################

import pathlib

import matplotlib

matplotlib.use("Agg")  # has to be set before pyplot is imported

import matplotlib.pyplot
import numpy
import pytest
from matplotlib.testing.compare import compare_images

from matplotlib_map_utils import config

BASELINE = pathlib.Path(__file__).parent / "baseline"
OUTPUT = pathlib.Path(__file__).parent / "output"

# How different an image can be before it fails (root-mean-square difference per pixel, from 0 to 255)
# See "Tolerance" in README.md for the measurements behind this number
TOLERANCE = 0.5

# matplotlib 3.11 changed how text is drawn, which moves most elements by a pixel
# The baselines were made after that, so images are only compared on this version or newer
IMAGES_FROM = (3, 11)


def pytest_addoption(parser):
    parser.addoption(
        "--update-baselines", action="store_true", help="overwrite the images in tests/baseline with the current output"
    )


# Every test starts from the same settings, and can't leak figures or set_size() into the next one
@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    monkeypatch.setattr(config, "DEFAULT_SIZE", "md")
    with matplotlib.rc_context():
        matplotlib.rcdefaults()
        matplotlib.rcParams.update(
            {
                "backend": "Agg",
                "font.family": "DejaVu Sans",  # ships with matplotlib, so it is the same on every machine
                "text.hinting": "none",
                "text.hinting_factor": 8,
            }
        )
        yield
        matplotlib.pyplot.close("all")


# Creates a blank "map": no geodata is needed, as every element only looks at the limits of the axis
# The default limits are 500km x 250km when read as EPSG:3857
@pytest.fixture
def new_map():
    def _new_map(xlim=(0, 500_000), ylim=(0, 250_000), figsize=(5, 2.5)):
        fig, ax = matplotlib.pyplot.subplots(figsize=figsize, dpi=100)
        fig.subplots_adjust(0.02, 0.02, 0.98, 0.98)
        # Not white, so that the (white) outlines around text are visible
        ax.set(xlim=xlim, ylim=ylim, xticks=[], yticks=[], facecolor="lightsteelblue")
        return fig, ax

    return _new_map


# Draws a figure, and returns its pixels as an array
@pytest.fixture
def pixels():
    def _pixels(fig):
        fig.canvas.draw()
        return numpy.asarray(fig.canvas.buffer_rgba()).copy()

    return _pixels


# Compares a figure to tests/baseline/{name}.png
@pytest.fixture
def check_image(request):
    if matplotlib.__version_info__[:2] < IMAGES_FROM:
        pytest.skip(f"baseline images need matplotlib {IMAGES_FROM[0]}.{IMAGES_FROM[1]} or newer")

    def _check_image(fig, name):
        expected = BASELINE / f"{name}.png"
        if request.config.getoption("--update-baselines"):
            fig.savefig(expected, metadata={"Software": None})
            return
        if not expected.exists():
            pytest.fail(
                f"There is no baseline image for '{name}': run pytest with --update-baselines to create it, then check that it looks right"
            )
        OUTPUT.mkdir(exist_ok=True)
        actual = OUTPUT / f"{name}.png"
        fig.savefig(actual, metadata={"Software": None})
        message = compare_images(str(expected), str(actual), tol=TOLERANCE)
        if message is not None:
            pytest.fail(message, pytrace=False)

    return _check_image
