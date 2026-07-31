"""
Advisory Package (`game/views/advisory/__init__.py`)

Re-exports core advisory calculation functions for seamless import by dashboard module.
"""

from .chapter_advisories import calculate_chapter_advisories
from .subject_summaries import finalize_subject_summaries
from .smart_advisory import generate_smart_advisory_payload

__all__ = [
    'calculate_chapter_advisories',
    'finalize_subject_summaries',
    'generate_smart_advisory_payload',
]
