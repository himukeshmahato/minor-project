"""
Subject Summaries Module (`subject_summaries.py`)

Handles:
- Subject average accuracy aggregation
- Subject-level color coding
- Chronological subject attempt timeline generation for charts
"""

def finalize_subject_summaries(grouped_subjects, user, game_attempt_model):
    """
    Computes average subject accuracy and chronological subject history.
    """
    grouped_subjects_list = []
    subject_history = {}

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
