"""Turns the user's settings into the filters' criteria.

Settings and jobs are separate modules and may not import each other, so the
pipeline does the translation.
"""

from unghosted.modules.jobs import Criteria
from unghosted.modules.settings import Settings


def criteria_from_settings(settings: Settings) -> Criteria:
    # Not copied on purpose: skills, seniority and budget are for scoring, not filtering.
    # Engagement: settings and filters share the Engagement enum, so it is copied as is.
    # `Job.engagement_type` turns each source's spelling ("Full Time") into it.
    return Criteria(
        roles=list(settings.roles),
        engagement=list(settings.engagement),
        regions=list(settings.target_regions),
        max_age_days=settings.limits.max_posting_age_days,
    )
