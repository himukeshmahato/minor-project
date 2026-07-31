"""
Advisory Engine Router (`advisory_engine.py`)

Re-exports advisory package functions for backward-compatibility with dashboard module.
"""

from .advisory import (
    calculate_chapter_advisories,
    finalize_subject_summaries,
    generate_smart_advisory_payload
)

__all__ = [
    'calculate_chapter_advisories',
    'finalize_subject_summaries',
    'generate_smart_advisory_payload'
]
