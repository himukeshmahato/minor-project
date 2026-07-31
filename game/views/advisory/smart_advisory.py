"""
Smart Advisory Payload Module (`smart_advisory.py`)

Handles:
- Overall health grade calculation
- Personalised health message formulation
- Assembling smart advisory payload
"""

from .metrics_analytics import (
    calculate_improvement_velocity,
    calculate_learning_streak,
    calculate_today_activity,
)
from .action_cards import generate_action_cards


def generate_smart_advisory_payload(all_attempts, overall_avg, flat_advisories, user):
    """
    Assembles overall health grade, messaging, improvement velocity,
    learning streak, and action cards.
    """
    total_attempts = all_attempts.count()
    total_correct  = sum(a.correct_answers for a in all_attempts)
    total_qs       = sum(a.total_questions for a in all_attempts)

    weakest  = min(flat_advisories, key=lambda x: x['accuracy'], default=None)
    strongest = max(flat_advisories, key=lambda x: x['accuracy'], default=None)

    # Compute metrics analytics
    vel_data  = calculate_improvement_velocity(all_attempts)
    streak    = calculate_learning_streak(all_attempts)
    today_data = calculate_today_activity(all_attempts)

    # Dynamic Overall Health Grade & Personalised Message
    avg = round(overall_avg, 1)
    username = user.username
    weakest_title = weakest['title'] if weakest else None
    weakest_acc = weakest['accuracy'] if weakest else 0
    velocity_label = vel_data['velocity_label']
    velocity_color = vel_data['velocity_color']
    velocity = vel_data['velocity']

    if avg >= 80:
        health_grade = 'Excellent'
        health_icon  = '🏆'
        health_color = '#10b981'
        health_msg   = (
            f"Outstanding work, {username}! You have achieved {avg}% accuracy across "
            f"{total_attempts} sessions ({total_correct}/{total_qs} correct). "
            + (f"Your recent performance is trending up (+{velocity}%)!" if velocity > 0 else "Keep up this high consistency.")
        )
    elif avg >= 65:
        health_grade = 'Good'
        health_icon  = '👍'
        health_color = '#3b82f6'
        health_msg   = (
            f"Solid performance, {username}! Overall accuracy is {avg}% ({total_correct}/{total_qs} correct). "
            + (f"Focusing on '{weakest_title}' ({weakest_acc}%) will push you above 80%." if weakest_title else "")
        )
    elif avg >= 45:
        health_grade = 'Fair'
        health_icon  = '📘'
        health_color = '#fbbf24'
        health_msg   = (
            f"Keep pushing, {username}! You are at {avg}% overall accuracy across {total_qs} questions. "
            + (f"Improving '{weakest_title}' ({weakest_acc}%) will yield your biggest score gain." if weakest_title else "")
        )
    else:
        health_grade = 'Needs Work'
        health_icon  = '🔥'
        health_color = '#ef4444'
        health_msg   = (
            f"Don't give up, {username}! Current accuracy is {avg}% ({total_correct}/{total_qs} correct). "
            "Re-read PDF chapter notes and replay short 5-question rounds to build momentum."
        )

    # Action cards generation
    action_cards = generate_action_cards(
        weakest, strongest, vel_data, streak, flat_advisories
    )

    return {
        'grade':          health_grade,
        'icon':           health_icon,
        'color':          health_color,
        'message':        health_msg,
        'total_qs':       total_qs,
        'total_correct':  total_correct,
        'velocity':       velocity_label,
        'velocity_color': velocity_color,
        'streak':         streak,
        'action_cards':   action_cards,
        'today_acc':      today_data['today_acc'],
        'today_qs':       today_data['today_qs'],
    }
