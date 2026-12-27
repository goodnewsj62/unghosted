import pytest

from unghosted.modules.jobs.regions import country_of, is_known, regions_of, split_location, wanted_regions


@pytest.mark.parametrize(
    "part, region",
    [
        ("Germany", "europe"),
        ("nigeria", "africa"),
        ("Berlin", "europe"),
        ("Tokyo", "asia"),
        ("Sydney", "oceania"),
        ("Dubai", "middle east"),
        ("Sao Paulo", "latin america"),
        ("Toronto", "north america"),
    ],
)
def test_country_and_city_lookup(part, region):
    assert region in regions_of(part)


@pytest.mark.parametrize("alias", ["USA", "United States", "uk", "United Kingdom", "UAE"])
def test_aliases(alias):
    assert regions_of(alias)


def test_place_in_several_regions():
    assert regions_of("Turkey") == {"europe", "middle east"}
    assert {"north america", "latin america"} == regions_of("Mexico")


def test_lookup_ignores_case_and_spacing():
    assert regions_of("  NEW   york ") == {"north america"}


def test_unrecognized_part_is_empty():
    assert regions_of("Atlantis") == frozenset()


def test_substring_is_not_a_match():
    assert regions_of("Berlin Mitte") == frozenset()
    assert regions_of("Remote Germany") == frozenset()


@pytest.mark.parametrize("code", ["ca", "in", "de", "CA", "pl", "it"])
def test_two_letter_codes_are_not_matched(code):
    assert regions_of(code) == frozenset()


@pytest.mark.parametrize(
    "text",
    ["Berlin, Germany", "Berlin; Germany", "Berlin | Germany", "Berlin / Germany", "Berlin - Germany", " BERLIN ,  germany "],
)
def test_split_separators(text):
    assert split_location(text) == ["berlin", "germany"]


def test_split_keeps_hyphen_inside_a_word():
    assert split_location("Timor-Leste") == ["timor-leste"]


def test_wanted_regions_expands_groups():
    assert wanted_regions(["EMEA"]) == {"europe", "middle east", "africa"}
    assert wanted_regions(["apac", "Europe"]) == {"asia", "oceania", "europe"}
    assert wanted_regions(["Germany", "lagos"]) == set()


def test_country_of_aliases_and_cities_share_one_country():
    assert {country_of(n) for n in ["uk", "England", "Great Britain", "London", "united kingdom"]} == {"united kingdom"}
    assert {country_of(n) for n in ["usa", "US", "united states", "Austin"]} == {"united states"}
    assert country_of("UAE") == country_of("Dubai") == "united arab emirates"
    assert country_of("Atlantis") is None
    assert country_of("Europe") is None


def test_is_known():
    assert all(is_known(n) for n in ["Berlin", "uk", "Europe", "EMEA", "APAC", "EU", "Lagos"])
    assert not is_known("north africa")
