"""Map place names to world regions, for the location filter.

Public facts only. A place may belong to more than one region (Turkey, Egypt,
Mexico). Two-letter codes such as "ca", "in" or "de" are left out on purpose:
they are ambiguous (California or Canada). Lookup is by whole name, never by
substring.
"""

import re

REGIONS = ("africa", "europe", "north america", "latin america", "asia", "middle east", "oceania")

# Wanted-region words that stand for several regions.
GROUPS = {"emea": {"europe", "middle east", "africa"}, "apac": {"asia", "oceania"}}

_COUNTRIES = {
    "africa": (
        "algeria, angola, benin, botswana, burkina faso, burundi, cameroon, cape verde, central african republic, "
        "chad, comoros, congo, democratic republic of the congo, djibouti, egypt, equatorial guinea, eritrea, "
        "eswatini, ethiopia, gabon, gambia, ghana, guinea, ivory coast, kenya, lesotho, liberia, "
        "libya, madagascar, malawi, mali, mauritania, mauritius, morocco, mozambique, namibia, niger, nigeria, "
        "rwanda, senegal, seychelles, sierra leone, somalia, south africa, south sudan, sudan, tanzania, togo, "
        "tunisia, uganda, zambia, zimbabwe"
    ),
    "europe": (
        "albania, andorra, austria, belarus, belgium, bosnia and herzegovina, bulgaria, croatia, cyprus, "
        "czech republic, denmark, estonia, finland, france, germany, greece, hungary, iceland, ireland, "
        "italy, kosovo, latvia, liechtenstein, lithuania, luxembourg, malta, moldova, monaco, montenegro, "
        "netherlands, north macedonia, norway, poland, portugal, romania, russia, san marino, "
        "serbia, slovakia, slovenia, spain, sweden, switzerland, turkey, ukraine, united kingdom"
    ),
    "north america": "canada, united states, mexico",
    "latin america": (
        "argentina, belize, bolivia, brazil, chile, colombia, costa rica, cuba, dominican republic, ecuador, "
        "el salvador, guatemala, guyana, haiti, honduras, jamaica, mexico, nicaragua, panama, paraguay, peru, "
        "puerto rico, suriname, trinidad and tobago, uruguay, venezuela"
    ),
    "asia": (
        "afghanistan, armenia, azerbaijan, bangladesh, bhutan, brunei, cambodia, china, hong kong, india, "
        "indonesia, japan, kazakhstan, kyrgyzstan, laos, macau, malaysia, maldives, mongolia, myanmar, nepal, "
        "north korea, pakistan, philippines, russia, singapore, south korea, sri lanka, taiwan, tajikistan, "
        "thailand, timor-leste, turkmenistan, uzbekistan, vietnam"
    ),
    "middle east": (
        "bahrain, egypt, iran, iraq, israel, jordan, kuwait, lebanon, oman, palestine, qatar, saudi arabia, "
        "syria, turkey, united arab emirates, yemen"
    ),
    "oceania": "australia, fiji, new zealand, papua new guinea, samoa, tonga, vanuatu",
}

# Other names for the same country. A wanted alias matches every other alias and the country's cities.
_ALIASES = {
    "united kingdom": "uk, great britain, britain, england, scotland, wales, northern ireland",
    "united states": "usa, us, u.s., u.s.a., united states of america, america",
    "united arab emirates": "uae",
    "netherlands": "the netherlands, holland",
    "czech republic": "czechia",
    "turkey": "turkiye",
    "ivory coast": "cote d'ivoire",
    "democratic republic of the congo": "drc",
    "south korea": "korea",
}

_CITIES = {
    "nigeria": "lagos, abuja", "kenya": "nairobi", "ghana": "accra", "egypt": "cairo", "morocco": "casablanca",
    "south africa": "cape town, johannesburg", "rwanda": "kigali", "ethiopia": "addis ababa", "senegal": "dakar",
    "tunisia": "tunis", "algeria": "algiers", "tanzania": "dar es salaam", "uganda": "kampala",
    "ivory coast": "abidjan",
    "united kingdom": "london, edinburgh, manchester", "france": "paris",
    "germany": "berlin, munich, hamburg, frankfurt, cologne", "spain": "madrid, barcelona",
    "portugal": "lisbon, porto", "italy": "rome, milan", "netherlands": "amsterdam", "belgium": "brussels",
    "austria": "vienna", "switzerland": "zurich, geneva", "ireland": "dublin", "sweden": "stockholm",
    "denmark": "copenhagen", "norway": "oslo", "finland": "helsinki", "poland": "warsaw",
    "czech republic": "prague", "hungary": "budapest", "romania": "bucharest", "greece": "athens",
    "turkey": "istanbul", "ukraine": "kyiv", "estonia": "tallinn", "latvia": "riga", "lithuania": "vilnius",
    "serbia": "belgrade", "bulgaria": "sofia", "croatia": "zagreb",
    "united states": (
        "new york, san francisco, los angeles, chicago, boston, seattle, austin, denver, atlanta, miami, "
        "washington dc, washington d.c., dallas, houston, san diego, portland"
    ),
    "canada": "toronto, vancouver, montreal, ottawa, calgary", "mexico": "mexico city, guadalajara, monterrey",
    "brazil": "sao paulo, rio de janeiro", "argentina": "buenos aires", "colombia": "bogota, medellin",
    "chile": "santiago", "peru": "lima", "uruguay": "montevideo",
    "japan": "tokyo, osaka", "south korea": "seoul", "china": "beijing, shanghai, shenzhen",
    "india": "bangalore, bengaluru, mumbai, delhi, new delhi, hyderabad, chennai, pune, gurgaon, gurugram, kolkata",
    "indonesia": "jakarta", "philippines": "manila", "thailand": "bangkok", "malaysia": "kuala lumpur",
    "vietnam": "hanoi, ho chi minh city", "taiwan": "taipei", "pakistan": "karachi, lahore",
    "bangladesh": "dhaka", "sri lanka": "colombo",
    "united arab emirates": "dubai, abu dhabi", "saudi arabia": "riyadh, jeddah", "qatar": "doha",
    "israel": "tel aviv, jerusalem", "jordan": "amman", "lebanon": "beirut", "kuwait": "kuwait city",
    "bahrain": "manama", "oman": "muscat",
    "australia": "sydney, melbourne, brisbane, perth, adelaide, canberra", "new zealand": "auckland, wellington",
}

# Region words that name no country; they are also wanted-region words.
_TAGS = {"eu": "europe", "latam": "latin america"}
GROUPS = {**GROUPS, **{tag: {region} for tag, region in _TAGS.items()}}


def _names(text: str) -> list[str]:
    return [name.strip() for name in text.split(",")]


def _build() -> tuple[dict[str, frozenset[str]], dict[str, str]]:
    by_country: dict[str, set[str]] = {}
    for region, names in _COUNTRIES.items():
        for name in _names(names):
            by_country.setdefault(name, set()).add(region)
    regions: dict[str, frozenset[str]] = {}
    country: dict[str, str] = {}
    for name, found in by_country.items():
        regions[name], country[name] = frozenset(found), name
    for name, others in _ALIASES.items():
        for other in _names(others):
            regions[other], country[other] = regions[name], name
    for name, cities in _CITIES.items():
        for city in _names(cities):
            regions[city], country[city] = regions[name], name
    for tag, region in _TAGS.items():
        regions[tag] = frozenset({region})
    return regions, country


_TABLE, _COUNTRY = _build()

_SEPARATORS = re.compile(r"[,;|/]|\s-\s")


def split_location(location: str) -> list[str]:
    """Split on commas, semicolons, pipes, slashes and " - "; lower-case, collapse spaces."""
    parts = (" ".join(part.lower().split()) for part in _SEPARATORS.split(location))
    return [part for part in parts if part]


def regions_of(part: str) -> frozenset[str]:
    """Regions a whole part belongs to. Empty means the part is unrecognized."""
    return _TABLE.get(" ".join(part.lower().split()), frozenset())


def country_of(name: str) -> str | None:
    """The one country a country name, alias or city stands for, or None."""
    return _COUNTRY.get(" ".join(name.lower().split()))


def is_known(name: str) -> bool:
    """True when the name is a table place, a region, or "emea"/"apac"/"eu"/"latam"."""
    name = " ".join(name.lower().split())
    return name in _TABLE or name in REGIONS or name in GROUPS


def wanted_regions(names: list[str]) -> set[str]:
    """The table regions named in a criteria list, expanding "emea" and "apac"."""
    wanted: set[str] = set()
    for name in names:
        name = " ".join(name.lower().split())
        if name in REGIONS:
            wanted.add(name)
        wanted |= GROUPS.get(name, set())
    return wanted
