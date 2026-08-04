"""
Advisory Engine (`advisory.py`)

Unified module combining all advisory logic:
  - Metrics Analytics     : velocity, streak, today's activity
  - Action Cards          : dynamic recommendation cards
  - Chapter Advisories    : per-chapter accuracy, trend, advice
  - Subject Summaries     : subject-level rollup and chart history
  - Smart Advisory        : overall health grade and payload assembly
"""

import re
from collections import defaultdict
from datetime import date, timedelta


# ─────────────────────────────────────────────────────────────────────────────
# 1. METRICS ANALYTICS
# Calculates student velocity trends, daily practice streaks, and today's overall activity metrics.
# ─────────────────────────────────────────────────────────────────────────────

def calculate_improvement_velocity(all_attempts):
    """
    Computes learning velocity using Method of Semi-Averages (Split-Half Analysis).
    Compares average accuracy of oldest 50% vs newest 50% of attempts.
    """
    acc_list_all = [round(a.accuracy, 1) for a in all_attempts]
    
    # --- Method of Semi-Averages (Split-Half Analysis) ---
    # 1. Divide chronological attempts into two equal halves (Early 50% vs Recent 50%)
    # 2. Compute average accuracy for each half
    # 3. Velocity = Recent Half Average - Early Half Average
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
        'velocity':        velocity,
        'first_half_avg':  first_half_avg,
        'second_half_avg': second_half_avg,
        'velocity_label':  velocity_label,
        'velocity_color':  velocity_color,
    }


def calculate_learning_streak(all_attempts):
    """
    Counts consecutive active calendar days with game attempts up to today.
    """
    # --- Active Learning Streak Algorithm ---
    # Traverses backward day-by-day from today to count unbroken consecutive practice days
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
    # --- Daily Progress Metrics ---
    # Filters attempts for today's date to calculate total questions attempted and daily accuracy
    today_attempts = all_attempts.filter(started_at__date=date.today())
    today_qs      = sum(a.total_questions for a in today_attempts)
    today_correct = sum(a.correct_answers for a in today_attempts)
    today_acc     = round((today_correct / today_qs * 100.0), 1) if today_qs > 0 else 0.0

    return {
        'today_attempts': today_attempts,
        'today_qs':       today_qs,
        'today_correct':  today_correct,
        'today_acc':      today_acc,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 2. ACTION CARDS
# Generates personalized recommendation cards targeting weak chapters, momentum gains, and daily goals.
# ─────────────────────────────────────────────────────────────────────────────

def generate_action_cards(weakest, strongest, velocity_metrics, streak, flat_advisories):
    """
    Generates targeted action cards for weakest chapter, improvement velocity,
    learning streak, mastered chapters, and PDF expansion incentives.
    """
    # --- Dynamic Recommendation Engine ---
    # Evaluates weakest topics, improvement velocity, and learning streaks to generate targeted action cards
    action_cards    = []
    velocity_label  = velocity_metrics['velocity_label']
    velocity_color  = velocity_metrics['velocity_color']
    velocity        = velocity_metrics['velocity']
    first_half_avg  = velocity_metrics['first_half_avg']
    second_half_avg = velocity_metrics['second_half_avg']

    # Card 1: Weakest chapter focus
    if weakest and weakest['accuracy'] < 80:
        gap = round(80.0 - weakest['accuracy'], 1)
        action_cards.append({
            'icon':    '⚠️',
            'color':   weakest['color'],
            'title':   f"Focus On: {weakest['chapter_name']}",
            'message': (
                f"Lowest accuracy chapter at {weakest['accuracy']}% ({weakest['attempts_count']} attempts). "
                f"Needs +{gap}% to reach 80% mastery. Play a targeted 5-question round now."
            ),
            'link':    f"/game/play/{weakest['pdf_id']}/",
            'cta':     'Start 5-Q Round',
        })

    # Card 2: Velocity / trend
    action_cards.append({
        'icon':    '📈' if velocity > 0 else ('📉' if velocity < 0 else '📊'),
        'color':   velocity_color,
        'title':   'Improvement Velocity',
        'message': (
            f"Comparing earlier sessions ({first_half_avg}%) to recent sessions ({second_half_avg}%): {velocity_label}. "
            + ("Great momentum — keep practicing!" if velocity > 5
               else ("Scores are dropping. Review notes before replaying." if velocity < -5
                     else "Performance is steady. Challenge yourself with more questions."))
        ),
        'link':    None,
        'cta':     None,
    })

    # Card 3: Streak card
    if streak >= 3:
        action_cards.append({
            'icon':    '🔥',
            'color':   '#fb923c',
            'title':   f'{streak}-Day Learning Streak!',
            'message': (
                "Incredible consistency! Daily practice is the fastest way to build "
                "long-term retention. Don't break the chain."
            ),
            'link':    None,
            'cta':     None,
        })
    elif streak == 0:
        action_cards.append({
            'icon':    '📅',
            'color':   '#94a3b8',
            'title':   'Start a Daily Streak',
            'message': (
                "You haven't played today yet. Even one short 5-question game session "
                "a day dramatically improves recall over time."
            ),
            'link':    '/quiz/upload/',
            'cta':     'Play Today',
        })

    # Card 4: Strongest chapter celebration
    if strongest and strongest['accuracy'] >= 80:
        action_cards.append({
            'icon':    '⭐',
            'color':   '#10b981',
            'title':   f"Mastered: {strongest['chapter_name']}",
            'message': (
                f"You scored {strongest['accuracy']}% on average in this chapter. "
                "Your conceptual understanding here is solid — great work!"
            ),
            'link':    f"/game/play/{strongest['pdf_id']}/",
            'cta':     'Challenge Mode',
        })

    # Card 5: Encourage uploading if only 1 chapter
    if len(flat_advisories) == 1:
        action_cards.append({
            'icon':    '📄',
            'color':   '#a78bfa',
            'title':   'Expand Your Knowledge',
            'message': (
                "You've only played one chapter. Upload more PDFs to discover "
                "your performance across different subjects and topics."
            ),
            'link':    '/quiz/upload/',
            'cta':     'Upload PDF',
        })

    return action_cards


# ─────────────────────────────────────────────────────────────────────────────
# 3. CHAPTER ADVISORIES
# Evaluates per-chapter accuracy, applies Semi-Averages(split-half) based trend analysis, and constructs tailored advice.
# ─────────────────────────────────────────────────────────────────────────────

def calculate_chapter_advisories(all_attempts):
    """
    Groups attempts by (subject, chapter title) and calculates:
    - Chapter combined accuracy
    - Chapter progress delta using Method of Semi-Averages
    - Tailored dynamic advice statements
    - Chapter history timeline for chart rendering
    """
    chapter_attempts_map = defaultdict(list)
    chapter_pdf_map      = {}

    for attempt in all_attempts.select_related('pdf'):
        if attempt.pdf:
            key = (attempt.pdf.subject, attempt.pdf.title)
            chapter_attempts_map[key].append(attempt)
            chapter_pdf_map[key] = attempt.pdf

    grouped_subjects   = {}
    chapter_history    = {}
    flat_advisories    = []
    chapter_labels     = []
    chapter_accuracies = []
    chapter_colors     = []

    for key, pdf_attempts in chapter_attempts_map.items():
        subj, title = key
        rep_pdf = chapter_pdf_map[key]

        # 1. Average chapter accuracy across all attempts (rounded to 1 decimal place)
        pdf_avg        = round(sum(a.accuracy for a in pdf_attempts) / len(pdf_attempts), 1)
        attempts_count = len(pdf_attempts)
        first_acc      = round(pdf_attempts[0].accuracy, 1)
        latest_acc     = round(pdf_attempts[-1].accuracy, 1)

        # --- Method of Semi-Averages (Split-Half Analysis for N >= 3) ---
        # 1. Splits attempts into Early Half vs Recent Half to measure progress trend (Delta)
        # 2. Delta = Recent Half Average - Early Half Average (rounded to 1 decimal place with ', 1')
        if attempts_count >= 3:
            mid_ch        = attempts_count // 2
            early_ch_avg  = sum(a.accuracy for a in pdf_attempts[:mid_ch]) / mid_ch
            recent_ch_avg = sum(a.accuracy for a in pdf_attempts[mid_ch:]) / (attempts_count - mid_ch)
            delta         = round(recent_ch_avg - early_ch_avg, 1)  # Delta calculation via Semi-Averages
        else:
            delta = round(latest_acc - first_acc, 1)  # Fallback for N < 3: Latest attempt minus First attempt

        chapter_label = f"{subj} > {title[:25]}{'…' if len(title) > 25 else ''}"

        if pdf_avg >= 80:
            color = "#10b981"
        elif pdf_avg >= 50:
            color = "#fbbf24"
        else:
            color = "#ef4444"

        if attempts_count == 1:
            if pdf_avg >= 80:
                advice = f"Strong start at {pdf_avg}%! Replay again later to confirm long-term retention."
            elif pdf_avg >= 50:
                advice = f"Baseline set at {pdf_avg}%. Replay another round to solidify core concepts."
            else:
                advice = f"Initial score is {pdf_avg}%. Review source notes before your next attempt."
        else:
            if delta > 0:
                if pdf_avg >= 80:
                    advice = f"Mastery achieved! Up +{delta}% over {attempts_count} sessions (latest: {latest_acc}%)."
                else:
                    gap    = round(80.0 - pdf_avg, 1)
                    advice = f"Improving trend (+{delta}% over {attempts_count} rounds). Need +{gap}% to hit mastery."
            elif delta < 0:
                advice = f"Score dropped by {abs(delta)}% across {attempts_count} sessions (from {first_acc}% to {latest_acc}%). Review weak concepts."
            else:
                if pdf_avg >= 80:
                    advice = f"Consistently strong performance ({pdf_avg}%) across {attempts_count} game rounds."
                else:
                    gap    = round(80.0 - pdf_avg, 1)
                    advice = f"Steady at {pdf_avg}% across {attempts_count} attempts. Focus on missed explanations to gain +{gap}%."

        chapter_data = {
            'chapter_name':   f"{subj} > {title}",
            'title':          title,
            'accuracy':       pdf_avg,
            'attempts_count': attempts_count,
            'delta':          delta,
            'advice':         advice,
            'color':          color,
            'pdf_id':         rep_pdf.id,
        }
        flat_advisories.append(chapter_data)

        if subj not in grouped_subjects:
            safe_subj = re.sub(r'[^a-zA-Z0-9_]', '_', subj)
            grouped_subjects[subj] = {
                'subject_name': subj,
                'safe_id':      safe_subj,
                'chapters':     [],
                'total_acc':    0,
                'count':        0,
                'avg_accuracy': 0,
                'color':        '#fbbf24',
            }

        grouped_subjects[subj]['chapters'].append(chapter_data)
        grouped_subjects[subj]['total_acc'] += pdf_avg
        grouped_subjects[subj]['count']     += 1

        chapter_labels.append(chapter_label)
        chapter_accuracies.append(pdf_avg)
        chapter_colors.append(color)

        labels   = [f'#{i+1}' for i, _ in enumerate(pdf_attempts)]
        acc_list = [round(a.accuracy, 1) for a in pdf_attempts]
        chapter_history[str(rep_pdf.id)] = {
            'title':      f"{subj} > {title}",
            'labels':     labels,
            'accuracies': acc_list,
        }

    return {
        'grouped_subjects':   grouped_subjects,
        'flat_advisories':    flat_advisories,
        'chapter_history':    chapter_history,
        'chapter_pdf_map':    chapter_pdf_map,
        'chapter_labels':     chapter_labels,
        'chapter_accuracies': chapter_accuracies,
        'chapter_colors':     chapter_colors,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. SUBJECT SUMMARIES
# Aggregates chapter-level performance into high-level subject rollups and chronological history charts.
# ─────────────────────────────────────────────────────────────────────────────

def finalize_subject_summaries(grouped_subjects, user, game_attempt_model):
    """
    Computes average subject accuracy and chronological subject history.
    """
    grouped_subjects_list = []
    subject_history       = {}

    for subj, g_data in grouped_subjects.items():
        g_data['avg_accuracy'] = round(g_data['total_acc'] / g_data['count'], 1) if g_data['count'] > 0 else 0
        if g_data['avg_accuracy'] >= 80:
            g_data['color'] = "#10b981"
        elif g_data['avg_accuracy'] >= 50:
            g_data['color'] = "#fbbf24"
        else:
            g_data['color'] = "#ef4444"

        grouped_subjects_list.append(g_data)

        subj_attempts = game_attempt_model.objects.filter(user=user, pdf__subject=subj).order_by('started_at')
        labels   = [f'#{i+1}' for i, _ in enumerate(subj_attempts)]
        acc_list = [round(a.accuracy, 1) for a in subj_attempts]
        subject_history[g_data['safe_id']] = {
            'title':      f"Subject: {subj}",
            'labels':     labels,
            'accuracies': acc_list,
        }

    return grouped_subjects_list, subject_history


# ─────────────────────────────────────────────────────────────────────────────
# 5. SMART ADVISORY PAYLOAD
# Assembles overall student health grades, motivational messaging, and final dashboard data payloads.
# ─────────────────────────────────────────────────────────────────────────────

def generate_smart_advisory_payload(all_attempts, overall_avg, flat_advisories, user):
    """
    Assembles overall health grade, messaging, improvement velocity,
    learning streak, and action cards.
    """
    # --- Overall Learning Health Grade Assessment ---
    # Categorizes overall student health grade (Excellent / Good / Fair / Needs Work) based on weighted accuracy
    total_attempts = all_attempts.count()
    total_correct  = sum(a.correct_answers for a in all_attempts)
    total_qs       = sum(a.total_questions  for a in all_attempts)

    weakest   = min(flat_advisories, key=lambda x: x['accuracy'], default=None)
    strongest = max(flat_advisories, key=lambda x: x['accuracy'], default=None)

    vel_data   = calculate_improvement_velocity(all_attempts)
    streak     = calculate_learning_streak(all_attempts)
    today_data = calculate_today_activity(all_attempts)

    avg           = round(overall_avg, 1)
    username      = user.username
    weakest_title = weakest['title']    if weakest else None
    weakest_acc   = weakest['accuracy'] if weakest else 0
    velocity      = vel_data['velocity']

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

    action_cards = generate_action_cards(weakest, strongest, vel_data, streak, flat_advisories)

    return {
        'grade':          health_grade,
        'icon':           health_icon,
        'color':          health_color,
        'message':        health_msg,
        'total_qs':       total_qs,
        'total_correct':  total_correct,
        'velocity':       vel_data['velocity_label'],
        'velocity_color': vel_data['velocity_color'],
        'streak':         streak,
        'action_cards':   action_cards,
        'today_acc':      today_data['today_acc'],
        'today_qs':       today_data['today_qs'],
    }
