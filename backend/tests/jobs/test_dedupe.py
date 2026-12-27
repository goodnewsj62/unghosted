from unghosted.core.shared.types import Job
from unghosted.modules.jobs.dedupe import dedupe


def make(job_id="1", locations=("Tokyo",), **fields) -> Job:
    values = dict(
        source="greenhouse",
        board="acme",
        job_id=job_id,
        title="Regional Research Economist",
        locations=list(locations),
        posted_at=None,
        engagement="Full Time",
        pay=None,
        description="Study markets.\nWrite reports.",
        url=f"https://example.com/{job_id}",
        apply_url=f"https://example.com/{job_id}/apply",
    )
    values.update(fields)
    return Job(**values)


def test_merges_and_unions_locations_in_order():
    jobs = [make("1", ["Tokyo"]), make("2", ["Bangalore"]), make("3", ["Sydney", "Tokyo"])]
    result = dedupe(jobs)
    assert len(result) == 1
    assert result[0].locations == ["Tokyo", "Bangalore", "Sydney"]


def test_keeps_first_jobs_fields():
    first = make("1", engagement="Contract", url="https://a.example/1")
    second = make("2", engagement="Full Time", url="https://a.example/2")
    result = dedupe([first, second])[0]
    assert result.job_id == "1"
    assert result.engagement == "Contract"
    assert result.url == "https://a.example/1"
    assert result.apply_url == first.apply_url


def test_location_spelling_trimmed_case_insensitive_first_spelling_kept():
    result = dedupe([make("1", ["New York"]), make("2", ["  new   york "]), make("3", ["NYC"])])
    assert result[0].locations == ["New York", "NYC"]


def test_different_board_or_source_not_merged():
    assert len(dedupe([make("1"), make("2", board="other")])) == 2
    assert len(dedupe([make("1"), make("2", source="ashby")])) == 2


def test_same_title_different_description_not_merged():
    jobs = [make("1"), make("2", description="Build bridges.")]
    assert len(dedupe(jobs)) == 2


def test_description_whitespace_case_and_urls_ignored():
    other = "  STUDY   markets.\n\nwrite reports. https://tracker.example/x?id=2 "
    jobs = [make("1", description="Study markets. Write reports. www.a.example/1"), make("2", description=other)]
    assert len(dedupe(jobs)) == 1


def test_title_whitespace_and_case_ignored():
    assert len(dedupe([make("1"), make("2", title="  regional  research ECONOMIST ")])) == 1


def test_order_follows_first_appearance_of_each_group():
    a1, b1, a2 = make("1"), make("2", title="Other Role"), make("3", locations=["Sydney"])
    result = dedupe([a1, b1, a2])
    assert [job.job_id for job in result] == ["1", "2"]
    assert result[0].locations == ["Tokyo", "Sydney"]


def test_empty_input():
    assert dedupe([]) == []


def test_input_not_mutated():
    jobs = [make("1", ["Tokyo"]), make("2", ["Sydney"])]
    before = [job.model_copy(deep=True) for job in jobs]
    dedupe(jobs)
    assert jobs == before
    assert jobs[0].locations == ["Tokyo"]


def test_merged_ids_lists_the_other_jobs_never_its_own():
    result = dedupe([make("1", ["Tokyo"]), make("2", ["Bangalore"]), make("3", ["Sydney"])])[0]
    assert result.job_id == "1"
    assert result.merged_ids == ["2", "3"]


def test_job_that_was_not_merged_has_no_merged_ids():
    assert dedupe([make("1")])[0].merged_ids == []


def test_same_id_seen_twice_is_not_listed_as_merged():
    result = dedupe([make("1"), make("1")])[0]
    assert result.merged_ids == []


def test_earlier_merges_are_kept_when_merged_again():
    earlier = make("1", merged_ids=["8", "9"])
    later = make("2", merged_ids=["9", "10"])
    result = dedupe([earlier, later])[0]
    assert result.merged_ids == ["8", "9", "2", "10"]


def test_merged_ids_do_not_change_the_input():
    first = make("1", merged_ids=["8"])
    dedupe([first, make("2")])
    assert first.merged_ids == ["8"]
