"""Made-up postings in Greenhouse's real format."""

from datetime import datetime, timedelta, timezone

import httpx
import pytest

from unghosted.modules.jobs.sources import greenhouse

FULL = {
    "id": 4400000001,
    "title": "Senior Backend Engineer",
    "absolute_url": "https://job-boards.greenhouse.io/example/jobs/4400000001",
    "location": {"name": "Remote, US | Lisbon, Portugal; Lisbon, Portugal"},
    "first_published": "2025-12-01T07:00:00-05:00",
    "updated_at": "2025-12-05T10:00:00-05:00",
    "content": (
        "&lt;div&gt;&lt;h2&gt;About us&lt;/h2&gt;\n&lt;p&gt;We build tools &amp;amp; more.&lt;/p&gt;"
        "&lt;ul&gt;&lt;li&gt;Python&amp;nbsp;3&lt;/li&gt;&lt;li&gt;React&lt;/li&gt;&lt;/ul&gt;&lt;/div&gt;"
    ),
}

MINIMAL = {
    "id": 4400000002,
    "title": "Designer",
    "absolute_url": "https://job-boards.greenhouse.io/example/jobs/4400000002",
    "location": {"name": ""},
    "first_published": None,
    "content": "",
}


def test_basic_fields():
    job = greenhouse.parse("example", [FULL])[0]
    assert (job.source, job.board, job.job_id) == ("greenhouse", "example", "4400000001")
    assert job.title == "Senior Backend Engineer"
    assert job.url == job.apply_url == FULL["absolute_url"]
    assert job.pay is None and job.engagement is None


def test_locations_are_split_and_deduplicated():
    assert greenhouse.parse("example", [FULL])[0].locations == ["Remote, US", "Lisbon, Portugal"]


def test_date_is_converted_to_utc():
    posted = greenhouse.parse("example", [FULL])[0].posted_at
    assert posted == datetime(2025, 12, 1, 12, tzinfo=timezone.utc)
    assert posted.utcoffset() == timedelta(0)


def test_escaped_html_becomes_plain_text():
    text = greenhouse.parse("example", [FULL])[0].description
    assert text == "About us\nWe build tools & more.\nPython 3\nReact"


def test_missing_optional_fields():
    job = greenhouse.parse("example", [MINIMAL])[0]
    assert job.locations == []
    assert job.posted_at is None
    assert job.description == ""


def test_a_malformed_posting_is_skipped_and_the_rest_kept(caplog):
    broken = {"id": 1, "title": "No link"}
    jobs = greenhouse.parse("example", [FULL, broken, MINIMAL])
    assert [j.job_id for j in jobs] == ["4400000001", "4400000002"]
    assert "Skipped a malformed Greenhouse posting" in caplog.text


def client_returning(status, body, seen=None):
    def answer(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json=body)

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_fetch_asks_for_content_and_returns_jobs():
    seen = []
    with client_returning(200, {"jobs": [FULL], "meta": {"total": 1}}, seen) as client:
        jobs = greenhouse.fetch(client, "example")
    assert [j.job_id for j in jobs] == ["4400000001"]
    assert seen[0].url.path == "/v1/boards/example/jobs"
    assert seen[0].url.params["content"] == "true"


@pytest.mark.parametrize("status", [404, 500])
def test_fetch_raises_on_an_error_response(status):
    with client_returning(status, {"ok": False}) as client:
        with pytest.raises(httpx.HTTPStatusError):
            greenhouse.fetch(client, "example")
