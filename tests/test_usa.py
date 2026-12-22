import pytest

from matplotlib_map_utils.utils import USA


@pytest.fixture(scope="module")
def usa():
    return USA()


def test_counts(usa):
    assert len(usa.states) == 50
    assert len(usa.filter_contiguous(True)) == 49  # the lower 48, plus DC


@pytest.mark.parametrize("fips", [13, "13", "13121"])  # the last is a county, which is cut down to its state
def test_filter_fips(usa, fips):
    assert usa.filter_fips(fips, to_return="name") == "Georgia"


def test_filter_fips_adds_leading_zeros(usa):
    assert usa.filter_fips(1) == "AL"


def test_filter_name(usa):
    assert usa.filter_name(" georgia ", to_return="abbr") == "GA"
    assert usa.filter_name("Washington, D.C.") == usa.filter_name("District of Columbia") == "11"


def test_filters_combine(usa):
    assert usa.filter(region="West", contiguous=False, state=True, to_return="abbr") == ["AK", "HI"]


def test_no_return_type_gives_the_full_entries(usa):
    # This used to crash
    assert [j["abbr"] for j in usa.filter_name("Georgia", to_return=None)] == ["GA"]


def test_invalid_filter_warns(usa):
    with pytest.warns(UserWarning, match="Invalid region filter"):
        assert usa.filter_region("Atlantis") is None
