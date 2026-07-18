# pyrefly: ignore [missing-import]
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.utils import timezone
from datetime import timedelta
import json
from quiz.models import PDFDocument, Question
from .models import GameAttempt
from django.views.decorators.csrf import csrf_exempt


def play_game(request, pdf_id):
    pdf_doc = get_object_or_404(PDFDocument, id=pdf_id)
    ai_message = request.session.pop('ai_message', '')
    return render(request, 'game/play.html', {'pdf_id': pdf_id, 'pdf_title': pdf_doc.title, 'ai_message': ai_message})


def get_questions(request, pdf_id):
    pdf_doc = get_object_or_404(PDFDocument, id=pdf_id)
    questions = Question.objects.filter(pdf=pdf_doc)
    questions_data = []
    limit = request.GET.get('limit')

    for q in questions:
        questions_data.append({
            'id': q.id,
            'question': q.question_text,
            'options': {
                'A': q.option_a,
                'B': q.option_b,
                'C': q.option_c,
                'D': q.option_d
            },
            'correct_answer': q.correct_answer,
            'explanation': q.explanation
        })

    if limit and limit.isdigit():
        questions_data = questions_data[:int(limit)]

    if not questions_data:
        print(f"DEBUG: No questions found in DB for PDF ID {pdf_id}")

    return JsonResponse({'questions': questions_data, 'count': len(questions_data)})


@csrf_exempt
def submit_score(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        pdf_doc = get_object_or_404(PDFDocument, id=data.get('pdf_id'))

        attempt = GameAttempt.objects.create(
            pdf=pdf_doc,
            user=request.user if request.user.is_authenticated else None,
            total_questions=data.get('total_questions', 0),
            correct_answers=data.get('correct_answers', 0),
            wrong_answers=data.get('wrong_answers', 0),
            score=data.get('score', 0),
            accuracy=data.get('accuracy', 0.0),
            attempt_log=data.get('attempt_log', [])
        )
        return JsonResponse({'status': 'success', 'attempt_id': attempt.id})
    return JsonResponse({'status': 'error'})


def show_result(request, attempt_id):
    attempt = get_object_or_404(GameAttempt, id=attempt_id)

    # Hydrate explanations from DB for any log entry that is missing one.
    # This handles: (a) old questions generated before the prompt included explanation,
    # (b) any case where the JS stored a null value.
    hydrated_log = []
    for raw_item in attempt.attempt_log:
        item = dict(raw_item)
        if not item.get('explanation'):
            q_obj = None
            # Primary: look up by question ID (stored since the JS fix)
            if item.get('question_id'):
                q_obj = Question.objects.filter(id=item['question_id']).first()
            # Fallback: match by question text within the same PDF
            if not q_obj and item.get('question'):
                q_obj = Question.objects.filter(
                    pdf=attempt.pdf,
                    question_text=item['question']
                ).first()
            if q_obj and q_obj.explanation:
                item['explanation'] = q_obj.explanation
        hydrated_log.append(item)

    return render(request, 'game/result.html', {
        'attempt': attempt,
        'hydrated_log': hydrated_log
    })


@login_required(login_url='/quiz/login/')
def dashboard(request):
    # Fetch all attempts ordered chronologically
    all_attempts = GameAttempt.objects.filter(user=request.user).order_by('started_at')

    # Last 10 attempts for the progress-over-time chart
    chart_attempts = list(all_attempts.reverse()[:10])[::-1]
    test_labels = [f"Test {i+1}" for i, _ in enumerate(chart_attempts)]
    accuracies = [round(a.accuracy, 1) for a in chart_attempts]

    overall_avg = all_attempts.aggregate(Avg('accuracy'))['accuracy__avg'] or 0
    total_days_active = all_attempts.dates('started_at', 'day').count()

    latest_2 = GameAttempt.objects.filter(user=request.user).order_by('-started_at')[:2]
    trend_str = "0%"
    if len(latest_2) == 2:
        diff = latest_2[0].accuracy - latest_2[1].accuracy
        trend_str = f"{'+' if diff > 0 else ''}{round(diff, 1)}%"

    advisories = []
    chapter_labels = []
    chapter_accuracies = []
    chapter_colors = []

    attempted_pdfs = PDFDocument.objects.filter(gameattempt__user=request.user).distinct()
    
    grouped_subjects = {}
    chapter_history = {}
    subject_history = {}
    flat_advisories = []

    for idx, pdf in enumerate(attempted_pdfs):
        pdf_attempts = GameAttempt.objects.filter(user=request.user, pdf=pdf).order_by('started_at')
        pdf_avg = pdf_attempts.aggregate(Avg('accuracy'))['accuracy__avg'] or 0
        pdf_avg = round(pdf_avg, 1)
        chapter_label = f"{pdf.subject} > {pdf.title[:25]}{'…' if len(pdf.title) > 25 else ''}"

        if pdf_avg >= 80:
            advice = "Congratulations. Your corrected score is high and your base concept is strong."
            color = "#10b981"  # Green
        elif pdf_avg >= 50:
            advice = "More practice is needed. Revise examples and repeat one short game round."
            color = "#fbbf24"  # Yellow
        else:
            advice = "Needs improvement. Revise this chapter neatly from the PDF before replaying."
            color = "#ef4444"  # Red

        chapter_data = {
            'chapter_name': f"{pdf.subject} > {pdf.title}",
            'title': pdf.title,
            'accuracy': pdf_avg,
            'advice': advice,
            'color': color,
            'pdf_id': pdf.id
        }
        flat_advisories.append(chapter_data)
        
        subj = pdf.subject
        if subj not in grouped_subjects:
            # Create a safe string for dictionary keys in JS
            import re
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
        
        # Chapter history
        labels   = [f'#{i+1}' for i, _ in enumerate(pdf_attempts)]
        acc_list = [round(a.accuracy, 1) for a in pdf_attempts]
        chapter_history[str(pdf.id)] = {
            'title':      f"{pdf.subject} > {pdf.title}",
            'labels':     labels,
            'accuracies': acc_list,
        }

    # Finalize Subject averages and histories
    grouped_subjects_list = []
    for subj, g_data in grouped_subjects.items():
        g_data['avg_accuracy'] = round(g_data['total_acc'] / g_data['count'], 1) if g_data['count'] > 0 else 0
        if g_data['avg_accuracy'] >= 80:
            g_data['color'] = "#10b981"
        elif g_data['avg_accuracy'] >= 50:
            g_data['color'] = "#fbbf24"
        else:
            g_data['color'] = "#ef4444"
        
        grouped_subjects_list.append(g_data)
        
        # Subject chronological history
        subj_attempts = GameAttempt.objects.filter(user=request.user, pdf__subject=subj).order_by('started_at')
        labels   = [f'#{i+1}' for i, _ in enumerate(subj_attempts)]
        acc_list = [round(a.accuracy, 1) for a in subj_attempts]
        subject_history[g_data['safe_id']] = {
            'title':      f"Subject: {subj}",
            'labels':     labels,
            'accuracies': acc_list,
        }

    # ── Smart Advisory Logic ──────────────────────────────────────
    total_attempts = all_attempts.count()
    total_correct  = sum(a.correct_answers for a in all_attempts)
    total_qs       = sum(a.total_questions for a in all_attempts)

    # Overall health grade
    avg = round(overall_avg, 1)
    if avg >= 80:
        health_grade = 'Excellent'
        health_icon  = '🏆'
        health_color = '#10b981'
        health_msg   = (
            f"Outstanding work, {request.user.username}! "
            "Your overall accuracy is excellent. Keep up this consistency."
        )
    elif avg >= 65:
        health_grade = 'Good'
        health_icon  = '👍'
        health_color = '#3b82f6'
        health_msg   = (
            f"You're doing well, {request.user.username}! "
            "A focused review of weaker chapters will push you to the top tier."
        )
    elif avg >= 45:
        health_grade = 'Fair'
        health_icon  = '📘'
        health_color = '#fbbf24'
        health_msg   = (
            f"Keep pushing, {request.user.username}! "
            "Consistent daily practice on your weak chapters will make a big difference."
        )
    else:
        health_grade = 'Needs Work'
        health_icon  = '🔥'
        health_color = '#ef4444'
        health_msg   = (
            f"Don't give up, {request.user.username}! "
            "Start by re-reading the source PDFs, then replay shorter game rounds."
        )

    # Improvement velocity — compare accuracy of oldest half vs newest half
    acc_list_all = [round(a.accuracy, 1) for a in all_attempts]
    mid = max(len(acc_list_all) // 2, 1)
    first_half_avg  = sum(acc_list_all[:mid]) / mid if mid else 0
    second_half_avg = sum(acc_list_all[mid:]) / max(len(acc_list_all) - mid, 1) if len(acc_list_all) > mid else first_half_avg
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

    # Learning streak — count consecutive days active up to today
    from datetime import date
    active_dates = set(all_attempts.dates('started_at', 'day'))
    streak = 0
    check_day = date.today()
    while check_day in active_dates:
        streak += 1
        check_day = check_day.replace(day=check_day.day - 1) if check_day.day > 1 else (
            check_day.replace(month=check_day.month - 1, day=28) if check_day.month > 1
            else check_day.replace(year=check_day.year - 1, month=12, day=31)
        )

    # Weakest & strongest chapters
    weakest  = min(flat_advisories, key=lambda x: x['accuracy'], default=None)
    strongest = max(flat_advisories, key=lambda x: x['accuracy'], default=None)

    # Build targeted action cards
    action_cards = []

    # Card 1: Weakest chapter focus
    if weakest and weakest['accuracy'] < 80:
        action_cards.append({
            'icon':    '⚠️',
            'color':   weakest['color'],
            'title':   f"Focus On: {weakest['chapter_name']}",
            'message': (
                f"This chapter has your lowest accuracy ({weakest['accuracy']}%). "
                "Play a 5-question round right now to pinpoint knowledge gaps."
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
            f"Comparing your recent sessions to earlier ones: {velocity_label}. "
            + ("Great momentum — keep it up!" if velocity > 5
               else ("Your scores are slipping. Review notes before the next game." if velocity < -5
                     else "Your performance is stable. Challenge yourself with more questions."))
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

    smart_advisory = {
        'grade':       health_grade,
        'icon':        health_icon,
        'color':       health_color,
        'message':     health_msg,
        'total_qs':    total_qs,
        'total_correct': total_correct,
        'velocity':    velocity_label,
        'velocity_color': velocity_color,
        'streak':      streak,
        'action_cards': action_cards,
    }

    context = {
        'dates_json':            json.dumps(test_labels),
        'accuracies_json':       json.dumps(accuracies),
        'chapter_labels_json':   json.dumps(chapter_labels),
        'chapter_accuracies_json': json.dumps(chapter_accuracies),
        'chapter_colors_json':   json.dumps(chapter_colors),
        'chapter_history_json':  json.dumps(chapter_history),
        'subject_history_json':  json.dumps(subject_history),
        'overall_avg':           round(overall_avg, 1),
        'total_days_active':     total_days_active,
        'trend':                 trend_str,
        'grouped_subjects':      grouped_subjects_list,
        'smart_advisory':        smart_advisory,
        'has_data':              all_attempts.exists(),
    }

    return render(request, 'game/dashboard.html', context)
