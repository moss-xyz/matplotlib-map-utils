import sys

import pytest

pytestmark = pytest.mark.xfail(sys.version_info < (3, 11), strict=True, raises=TypeError, reason="known bug: USA can't be imported on Python 3.10")

@pytest.fixture
def usa():
    # Imported here so that the bug above only affects these tests
    from matplotlib_map_utils.utils import USA
    return USA()

def test_counts(usa):
    assert len(usa.states) == 50
    assert len(usa.filter_contiguous(True)) == 49 # the lower 48, plus DC

@pytest.mark.parametrize("fips", [13, "13", "13121"]) # the last is a county, which is cut down to its state
def test_filter_fips(usa, fips):
    assert usa.filter_fips(fips, to_return="name") == "Georgia"

def test_filter_fips_adds_leading_zeros(usa):
    assert usa.filter_fips(1) == "AL"

def test_filter_name(usa):
    assert usa.filter_name(" georgia ", to_return="abbr") == "GA"
    assert usa.filter_name("Washington, D.C.") == usa.filter_name("District of Columbia") == "11"

def test_filters_combine(usa):
    assert usa.filter(region="West", contiguous=False, state=True, to_return="abbr") == ["AK", "HI"]

def test_invalid_filter_warns(usa):
    with pytest.warns(UserWarning, match="Invalid region filter"):
        assert usa.filter_region("Atlantis") is None
