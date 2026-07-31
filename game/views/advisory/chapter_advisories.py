"""
Chapter Advisories Module (`chapter_advisories.py`)

Handles:
- Grouping attempts by subject and chapter title
- Combined chapter accuracy calculation across all attempts
- Method of Semi-Averages (Split-Half Trend Analysis) for progress delta
- Dynamic advice statement generation
"""

import re
from collections import defaultdict


def calculate_chapter_advisories(all_attempts):
    """
    Groups attempts by (subject, chapter title) and calculates:
    - Chapter combined accuracy (across all attempts)
    - Chapter progress delta using Method of Semi-Averages
    - Tailored dynamic advice statements
    - Chapter history timeline for chart rendering
    """
    chapter_attempts_map = defaultdict(list)
    chapter_pdf_map = {}
    
    for attempt in all_attempts.select_related('pdf'):
        if attempt.pdf:
            key = (attempt.pdf.subject, attempt.pdf.title)
            chapter_attempts_map[key].append(attempt)
            chapter_pdf_map[key] = attempt.pdf

    grouped_subjects = {}
    chapter_history = {}
    flat_advisories = []
    chapter_labels = []
    chapter_accuracies = []
    chapter_colors = []

    for key, pdf_attempts in chapter_attempts_map.items():
        subj, title = key
        rep_pdf = chapter_pdf_map[key]
        
        # Calculate combined accuracy for the same subject > same chapter across ALL attempts
        pdf_avg = round(sum(a.accuracy for a in pdf_attempts) / len(pdf_attempts), 1)
        attempts_count = len(pdf_attempts)
        first_acc = round(pdf_attempts[0].accuracy, 1)
        latest_acc = round(pdf_attempts[-1].accuracy, 1)
        
        # Method of Semi-Averages (Split-Half Trend Analysis)
        if attempts_count >= 3:
            mid_ch = attempts_count // 2
            early_ch_avg = sum(a.accuracy for a in pdf_attempts[:mid_ch]) / mid_ch
            recent_ch_avg = sum(a.accuracy for a in pdf_attempts[mid_ch:]) / (attempts_count - mid_ch)
            delta = round(recent_ch_avg - early_ch_avg, 1)
        else:
            delta = round(latest_acc - first_acc, 1)
        
        chapter_label = f"{subj} > {title[:25]}{'…' if len(title) > 25 else ''}"

        if pdf_avg >= 80:
            color = "#10b981"  # Green
        elif pdf_avg >= 50:
            color = "#fbbf24"  # Yellow
        else:
            color = "#ef4444"  # Red

        # Dynamic advice generation based on exact stats, attempts, and historical trend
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
                    gap = round(80.0 - pdf_avg, 1)
                    advice = f"Improving trend (+{delta}% over {attempts_count} rounds). Need +{gap}% to hit mastery."
            elif delta < 0:
                advice = f"Score dropped by {abs(delta)}% across {attempts_count} sessions (from {first_acc}% to {latest_acc}%). Review weak concepts."
            else:
                if pdf_avg >= 80:
                    advice = f"Consistently strong performance ({pdf_avg}%) across {attempts_count} game rounds."
                else:
                    gap = round(80.0 - pdf_avg, 1)
                    advice = f"Steady at {pdf_avg}% across {attempts_count} attempts. Focus on missed explanations to gain +{gap}%."

        chapter_data = {
            'chapter_name': f"{subj} > {title}",
            'title': title,
            'accuracy': pdf_avg,
            'attempts_count': attempts_count,
            'delta': delta,
            'advice': advice,
            'color': color,
            'pdf_id': rep_pdf.id
        }
        flat_advisories.append(chapter_data)
        
        if subj not in grouped_subjects:
            safe_subj = re.sub(r'[^a-zA-Z0-9_]', '_', subj)
            grouped_subjects[subj] = {
                'subject_name': subj,
                'safe_id': safe_subj,
                'chapters': [],
                'total_acc': 0,
                'count': 0,
                'avg_accuracy': 0,
                'color': '#fbbf24'
            }
            
        grouped_subjects[subj]['chapters'].append(chapter_data)
        grouped_subjects[subj]['total_acc'] += pdf_avg
        grouped_subjects[subj]['count'] += 1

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
        'grouped_subjects': grouped_subjects,
        'flat_advisories': flat_advisories,
        'chapter_history': chapter_history,
        'chapter_pdf_map': chapter_pdf_map,
        'chapter_labels': chapter_labels,
        'chapter_accuracies': chapter_accuracies,
        'chapter_colors': chapter_colors,
    }
