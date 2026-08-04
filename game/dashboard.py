"""
Dashboard View Module (`dashboard.py`)

Handles:
- User analytics dashboard rendering
- Historical attempt timeline serialization for Chart.js
- Coordination with Advisory Engine for smart advisory generation
"""

import json
# pyrefly: ignore [missing-import]
from django.shortcuts import render
# pyrefly: ignore [missing-import]
from django.contrib.auth.decorators import login_required
# pyrefly: ignore [missing-import]
from django.db.models import Avg
from game.models import GameAttempt
from .advisory import (
    calculate_chapter_advisories,
    finalize_subject_summaries,
    generate_smart_advisory_payload
)


@login_required(login_url='/quiz/login/')
def dashboard(request):
    """
    Renders user progress dashboard with:
    - Overall accuracy average and total active days
    - Trend comparison between latest 2 attempts
    - Chapter progress & dynamic advisories
    - Subject chronological histories
    - Smart advisory and action cards
    """
    all_attempts = GameAttempt.objects.filter(user=request.user).order_by('started_at')

    # ─────────────────────────────────────────────────────────────────────────
    # 1. ATTEMPT TIMELINE & ACCURACY METRICS
    # Extracts recent session attempts for Chart.js timeline and computes overall average
    # ─────────────────────────────────────────────────────────────────────────
    chart_attempts = list(all_attempts.reverse()[:10])[::-1]
    test_labels = [f"Test {i+1}" for i, _ in enumerate(chart_attempts)]
    accuracies = [round(a.accuracy, 1) for a in chart_attempts]

    overall_avg = all_attempts.aggregate(Avg('accuracy'))['accuracy__avg'] or 0.0
    total_days_active = all_attempts.dates('started_at', 'day').count()

    latest_2 = GameAttempt.objects.filter(user=request.user).order_by('-started_at')[:2]
    trend_str = "0%"
    if len(latest_2) == 2:
        diff = latest_2[0].accuracy - latest_2[1].accuracy
        trend_str = f"{'+' if diff > 0 else ''}{round(diff, 1)}%"

    # ─────────────────────────────────────────────────────────────────────────
    # 2. ADVISORY ENGINE & SUBJECT AGGREGATION
    # Triggers split-half progress calculations, subject rollups, and smart health payload
    # ─────────────────────────────────────────────────────────────────────────
    adv_data = calculate_chapter_advisories(all_attempts)
    
    grouped_subjects_list, subject_history = finalize_subject_summaries(
        adv_data['grouped_subjects'], request.user, GameAttempt
    )

    smart_advisory = generate_smart_advisory_payload(
        all_attempts, overall_avg, adv_data['flat_advisories'], request.user
    )

    attempted_pdfs = list(adv_data['chapter_pdf_map'].values())

    context = {
        'dates_json':              json.dumps(test_labels),
        'accuracies_json':         json.dumps(accuracies),
        'chapter_labels_json':     json.dumps(adv_data['chapter_labels']),
        'chapter_accuracies_json': json.dumps(adv_data['chapter_accuracies']),
        'chapter_colors_json':     json.dumps(adv_data['chapter_colors']),
        'chapter_history_json':    json.dumps(adv_data['chapter_history']),
        'subject_history_json':    json.dumps(subject_history),
        'overall_avg':             round(overall_avg, 1),
        'total_days_active':       total_days_active,
        'trend':                   trend_str,
        'grouped_subjects':        grouped_subjects_list,
        'smart_advisory':          smart_advisory,
        'has_data':                all_attempts.exists(),
        'attempted_pdfs':          attempted_pdfs,
    }

    return render(request, 'game/dashboard.html', context)
