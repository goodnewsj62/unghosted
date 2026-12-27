"""Made-up postings in Ashby's real format."""

from datetime import datetime, timezone

import httpx
import pytest

from unghosted.modules.jobs.sources import ashby

FULL = {
    "id": "11111111-aaaa-4bbb-8ccc-000000000001",
    "title": "Senior Full-Stack Engineer",
    "department": "Engineering",
    "employmentType": "Contract",
    "location": "Lisbon",
    "secondaryLocations": [
        {"location": "Berlin", "address": {"postalAddress": {"addressCountry": "Germany"}}},
        {"location": "Lisbon"},
    ],
    "publishedAt": "2025-12-01T10:30:00.500+02:00",
    "isListed": True,
    "isRemote": True,
    "workplaceType": "Remote",
    "jobUrl": "https://jobs.ashbyhq.com/example/11111111-aaaa-4bbb-8ccc-000000000001",
    "applyUrl": "https://jobs.ashbyhq.com/example/11111111-aaaa-4bbb-8ccc-000000000001/application",
    "descriptionHtml": "<p>We build tools.</p><ul><li>Python &amp; Django</li></ul>",
    "descriptionPlain": "We build tools.\n\nPython & Django",
    "compensation": {
        "summaryComponents": [
            {"compensationType": "EquityPercentage", "interval": "NONE", "currencyCode": None,
             "minValue": None, "maxValue": None},
            {"compensationType": "Salary", "interval": "1 YEAR", "currencyCode": "EUR",
             "minValue": 90000, "maxValue": 120000},
        ]
    },
}

# Optional fields left out or null.
MINIMAL = {
    "id": "11111111-aaaa-4bbb-8ccc-000000000002",
    "title": "Backend Engineer",
    "location": "Berlin",
    "publishedAt": "2025-12-01T10:30:00.500+00:00",
    "isListed": True,
    "workplaceType": None,
    "jobUrl": "https://jobs.ashbyhq.com/example/2",
    "applyUrl": "https://jobs.ashbyhq.com/example/2/application",
    "descriptionHtml": "<p>Join us.</p><p>Soon.</p>",
    "descriptionPlain": "",
    "compensation": None,
}


def test_basic_fields():
    job = ashby.parse("example", [FULL])[0]
    assert (job.source, job.board) == ("ashby", "example")
    assert job.job_id == FULL["id"]
    assert job.title == "Senior Full-Stack Engineer"
    assert job.engagement == "Contract"
    assert job.url.endswith("000000000001")
    assert job.apply_url.endswith("/application")


def test_locations_are_merged_without_repeats_and_remote_is_added():
    assert ashby.parse("example", [FULL])[0].locations == ["Lisbon", "Berlin", "Remote"]


def test_hybrid_is_not_remote():
    hybrid = {**FULL, "workplaceType": "Hybrid", "isRemote": True}
    assert "Remote" not in ashby.parse("example", [hybrid])[0].locations


def test_date_is_converted_to_utc():
    posted = ashby.parse("example", [FULL])[0].posted_at
    assert posted == datetime(2025, 12, 1, 8, 30, 0, 500000, tzinfo=timezone.utc)
    assert posted.utcoffset().total_seconds() == 0


def test_salary_becomes_pay_and_other_components_are_ignored():
    pay = ashby.parse("example", [FULL])[0].pay
    assert (pay.min, pay.max, pay.currency, pay.interval) == (90000, 120000, "EUR", "1 YEAR")


def test_description_prefers_plain_text():
    assert ashby.parse("example", [FULL])[0].description == "We build tools.\n\nPython & Django"


def test_missing_optional_fields_fall_back_to_html_description():
    job = ashby.parse("example", [MINIMAL])[0]
    assert job.locations == ["Berlin"]
    assert job.engagement is None
    assert job.pay is None
    assert job.description == "Join us.\nSoon."


def test_unlisted_postings_are_skipped():
    hidden = {**MINIMAL, "id": "hidden", "isListed": False}
    assert [j.job_id for j in ashby.parse("example", [hidden, FULL])] == [FULL["id"]]


def test_several_postings_and_none():
    assert len(ashby.parse("example", [FULL, MINIMAL])) == 2
    assert ashby.parse("example", []) == []


def test_a_malformed_posting_is_skipped_and_the_rest_kept(caplog):
    broken = {"id": "bad-1", "title": "No links"}
    jobs = ashby.parse("example", [FULL, broken, MINIMAL])
    assert [j.job_id for j in jobs] == [FULL["id"], MINIMAL["id"]]
    assert "bad-1" in caplog.text


def client_returning(status, body, seen=None):
    def answer(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json=body)

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_fetch_asks_for_compensation_and_returns_jobs():
    seen = []
    with client_returning(200, {"jobs": [FULL]}, seen) as client:
        jobs = ashby.fetch(client, "example")
    assert [j.job_id for j in jobs] == [FULL["id"]]
    assert seen[0].url.path == "/posting-api/job-board/example"
    assert seen[0].url.params["includeCompensation"] == "true"


@pytest.mark.parametrize("status", [404, 500])
def test_fetch_raises_on_an_error_response(status):
    with client_returning(status, {"ok": False}) as client:
        with pytest.raises(httpx.HTTPStatusError):
            ashby.fetch(client, "example")

def test_a_bad_date_skips_only_that_posting():
    bad = {**MINIMAL, "id": "bad-date", "publishedAt": "yesterday"}
    assert [j.job_id for j in ashby.parse("example", [bad, FULL])] == [FULL["id"]]
