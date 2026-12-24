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


def test_filter_lists_and_tuples(usa):
    assert usa.filter_abbr(["ga", "AL"], to_return="name") == ["Alabama", "Georgia"]
    assert usa.filter_fips((1, "13"), to_return="abbr") == ["AL", "GA"]
    assert usa.filter(region="South", division="East South Central", to_return="abbr") == ["AL", "KY", "MS", "TN"]


@pytest.mark.parametrize("key", ["region", "division", "omb", "bea"])
def test_every_listed_option_can_be_used(usa, key):
    options = getattr(usa, key + "s" if key in ("region", "division") else key)
    found = [j["fips"] for o in options for j in getattr(usa, f"filter_{key}")([o], to_return=None)]
    assert sorted(found) == sorted(j["fips"] for j in usa.jurisdictions if j[key] is not None)


def test_states_and_territories_do_not_overlap(usa):
    states, territories = ({j["fips"] for j in group} for group in (usa.states, usa.territories))
    assert not states & territories


# Up to v4.1.4 this crashed, if there was another filter after the one that didn't match anything
@pytest.mark.parametrize(
    "filters",
    [
        {"fips": 99, "name": "Georgia"},
        {"name": "Nowhere", "state": True},
        {"state": True, "territory": True, "bea": "Southeast"},
        {"name": "Nowhere"},
    ],
)
def test_no_matches_warns_once(usa, filters):
    with pytest.warns(UserWarning, match="No matching entities found") as warned:
        assert usa.filter(**filters) is None
    assert len(warned) == 1


# Up to v4.1.4 the invalid entries were always removed first, so this never found anything
def test_invalid_entries(usa):
    invalid = usa.filter_valid(False)
    assert {"03", "07", "14", "43", "52"} <= set(invalid)
    assert usa.filter(valid=False) == invalid
    assert not set(invalid) & set(usa.filter())
    assert len(usa.filter(valid=None)) == len(usa.filter()) + len(invalid)


def test_not_a_boolean_warns(usa):
    with pytest.warns(UserWarning, match="Only boolean values"):
        assert usa.filter_state("yes") is None


def test_invalid_return_type_warns(usa):
    with pytest.warns(UserWarning, match="Invalid to_return request"):
        assert usa.filter_fips(13, to_return="bogus")["name"] == "Georgia"
