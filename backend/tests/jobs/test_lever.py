"""Made-up postings in Lever's real format."""

from datetime import datetime, timezone

import httpx
import pytest

from unghosted.modules.jobs.sources import lever

FULL = {
    "id": "abc-123",
    "text": "Senior Full-Stack Engineer",
    "categories": {
        "commitment": "Contract",
        "location": "Remote",
        "team": "Engineering",
        "allLocations": ["Remote", "Lisbon"],
    },
    "createdAt": 1764547200000,
    "descriptionPlain": "We build tools.",
    "lists": [{"text": "You have", "content": "<li>Python &amp; Django</li><li>React</li>"}],
    "additionalPlain": "Equal opportunity employer.",
    "salaryRange": {"min": 50, "max": 70, "currency": "EUR", "interval": "per-hour-wage"},
    "hostedUrl": "https://jobs.lever.co/example/abc-123",
    "applyUrl": "https://jobs.lever.co/example/abc-123/apply",
}

# Optional fields left out.
MINIMAL = {
    "id": "def-456",
    "text": "Backend Engineer",
    "categories": {"location": "Berlin"},
    "createdAt": 1764547200000,
    "descriptionPlain": "Join us.",
    "hostedUrl": "https://jobs.lever.co/example/def-456",
    "applyUrl": "https://jobs.lever.co/example/def-456/apply",
}


# Step 1: parse


def test_basic_fields():
    job = lever.parse("example", [FULL])[0]
    assert (job.source, job.board, job.job_id) == ("lever", "example", "abc-123")
    assert job.title == "Senior Full-Stack Engineer"
    assert job.engagement == "Contract"
    assert job.url.endswith("/abc-123")
    assert job.apply_url.endswith("/apply")


def test_every_location_is_kept():
    assert lever.parse("example", [FULL])[0].locations == ["Remote", "Lisbon"]


def test_date_is_correct():
    assert lever.parse("example", [FULL])[0].posted_at == datetime(2025, 12, 1, tzinfo=timezone.utc)


def test_pay_is_kept_as_listed():
    pay = lever.parse("example", [FULL])[0].pay
    assert (pay.min, pay.max, pay.currency, pay.interval) == (50, 70, "EUR", "per-hour-wage")


def test_description_includes_the_requirements_as_plain_text():
    text = lever.parse("example", [FULL])[0].description
    for part in ("We build tools.", "You have", "Python & Django", "React", "Equal opportunity"):
        assert part in text
    assert "<li>" not in text


def test_missing_optional_fields():
    job = lever.parse("example", [MINIMAL])[0]
    assert job.locations == ["Berlin"]
    assert job.engagement is None
    assert job.pay is None
    assert job.description == "Join us."


def test_several_postings_and_none():
    assert [j.job_id for j in lever.parse("example", [FULL, MINIMAL])] == ["abc-123", "def-456"]
    assert lever.parse("example", []) == []


def test_a_malformed_posting_is_skipped_and_the_rest_kept():
    broken = {"id": "bad-1", "text": "No dates or links"}
    jobs = lever.parse("example", [FULL, broken, MINIMAL])
    assert [j.job_id for j in jobs] == ["abc-123", "def-456"]


# Step 2: fetch. MockTransport answers instead of the real site.


def client_returning(status, body, seen=None):
    def answer(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json=body)

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_fetch_asks_for_json_and_returns_jobs():
    seen = []
    with client_returning(200, [FULL], seen) as client:
        jobs = lever.fetch(client, "example")
    assert [j.job_id for j in jobs] == ["abc-123"]
    assert seen[0].url.path == "/v0/postings/example"
    assert seen[0].url.params["mode"] == "json"


@pytest.mark.parametrize("status", [404, 500])
def test_fetch_raises_on_an_error_response(status):
    with client_returning(status, {"ok": False}) as client:
        with pytest.raises(httpx.HTTPStatusError):
            lever.fetch(client, "example")
