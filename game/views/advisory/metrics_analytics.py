"""
Metrics Analytics Module (`metrics_analytics.py`)

Handles:
- Improvement velocity calculation (Method of Semi-Averages / Split-Half Analysis)
- Consecutive calendar day streak iteration
- Today's real-time performance analytics
"""

from datetime import date, timedelta


def calculate_improvement_velocity(all_attempts):
    """
    Computes learning velocity using Method of Semi-Averages (Split-Half Analysis).
    Compares average accuracy of oldest 50% vs newest 50% of attempts.
    """
    acc_list_all = [round(a.accuracy, 1) for a in all_attempts]
    mid = max(len(acc_list_all) // 2, 1)
    first_half_avg  = round(sum(acc_list_all[:mid]) / mid, 1) if mid else 0.0
    second_half_avg = round(sum(acc_list_all[mid:]) / max(len(acc_list_all) - mid, 1), 1) if len(acc_list_all) > mid else first_half_avg
    velocity        = round(second_half_avg - first_half_avg, 1)

    if velocity > 5:
        velocity_label = f'+{velocity}% improving 📈'
        velocity_color = '#10b981'
    elif velocity < -5:
        velocity_label = f'{velocity}% declining 📉'
        velocity_color = '#ef4444'
    else:
        velocity_label = 'Stable 📊'
        velocity_color = '#fbbf24'

    return {
        'velocity': velocity,
        'first_half_avg': first_half_avg,
        'second_half_avg': second_half_avg,
        'velocity_label': velocity_label,
        'velocity_color': velocity_color,
    }


def calculate_learning_streak(all_attempts):
    """
    Counts consecutive active calendar days with game attempts up to today.
    """
    active_dates = set(all_attempts.dates('started_at', 'day'))
    streak = 0
    check_day = date.today()
    while check_day in active_dates:
        streak += 1
        check_day -= timedelta(days=1)
    return streak


def calculate_today_activity(all_attempts):
    """
    Computes today's total questions, correct answers, and accuracy.
    """
    today_attempts = all_attempts.filter(started_at__date=date.today())
    today_qs = sum(a.total_questions for a in today_attempts)
    today_correct = sum(a.correct_answers for a in today_attempts)
    today_acc = round((today_correct / today_qs * 100.0), 1) if today_qs > 0 else 0.0

    return {
        'today_attempts': today_attempts,
        'today_qs': today_qs,
        'today_correct': today_correct,
        'today_acc': today_acc,
    }
