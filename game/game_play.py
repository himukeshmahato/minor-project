"""
Gameplay Views Module (`game_play.py`)

Handles:
- Active game session initialization (`play_game`)
- API endpoint for question retrieval (`get_questions`)
- Score submission and validation (`submit_score`)
- Attempt result rendering with explanation hydration (`show_result`)
"""

import json
# pyrefly: ignore [missing-import]
from django.shortcuts import render, get_object_or_404
# pyrefly: ignore [missing-import]
from django.http import JsonResponse
# pyrefly: ignore [missing-import]
from django.views.decorators.csrf import csrf_exempt
from quiz.models import PDFDocument, Question
from game.models import GameAttempt


# ─────────────────────────────────────────────────────────────────────────────
# 1. SESSION LOBBY & QUESTION API
# Initializes game scenes and serves serialized MCQ question data to Phaser
# ─────────────────────────────────────────────────────────────────────────────

def play_game(request, pdf_id):
    """Render game scene for a specific PDF chapter."""
    pdf_doc = get_object_or_404(PDFDocument, id=pdf_id)
    ai_message = request.session.pop('ai_message', '')
    return render(request, 'game/play.html', {
        'pdf_id': pdf_id,
        'pdf_title': pdf_doc.title,
        'ai_message': ai_message
    })


def get_questions(request, pdf_id):
    """API endpoint to fetch questions for a specific PDF chapter."""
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

    return JsonResponse({'questions': questions_data, 'count': len(questions_data)})


# ─────────────────────────────────────────────────────────────────────────────
# 2. SCORE SUBMISSION & ATTEMPT LOGGING
# Validates accuracy server-side within [0.0%, 100.0%] bounds and records attempt log
# ─────────────────────────────────────────────────────────────────────────────

@csrf_exempt
def submit_score(request):
    """
    API endpoint for score submission.
    Recalculates and validates accuracy server-side to enforce [0.0%, 100.0%] bounds.
    """
    if request.method == 'POST':
        data = json.loads(request.body)
        pdf_doc = get_object_or_404(PDFDocument, id=data.get('pdf_id'))
        attempt_log = data.get('attempt_log', [])

        if attempt_log:
            total_q = len(attempt_log)
            correct_q = len([i for i in attempt_log if i.get('status') == 'Correct'])
            wrong_q = total_q - correct_q
        else:
            correct_q = int(data.get('correct_answers', 0))
            total_q = max(int(data.get('total_questions', 0)), correct_q, 1)
            wrong_q = max(0, total_q - correct_q)

        # Calculate session accuracy bounded between 0.0% and 100.0%
        raw_accuracy = (correct_q / total_q * 100.0) if total_q > 0 else 0.0
        accuracy = min(100.0, max(0.0, round(raw_accuracy, 1)))

        attempt = GameAttempt.objects.create(
            pdf=pdf_doc,
            user=request.user if request.user.is_authenticated else None,
            total_questions=total_q,
            correct_answers=correct_q,
            wrong_answers=wrong_q,
            score=data.get('score', 0),
            accuracy=accuracy,
            attempt_log=attempt_log
        )
        return JsonResponse({'status': 'success', 'attempt_id': attempt.id})
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'})


# ─────────────────────────────────────────────────────────────────────────────
# 3. RESULT RENDERING & EXPLANATION HYDRATION
# Renders end-game attempt screen and fills in missing explanations from Question model
# ─────────────────────────────────────────────────────────────────────────────

def show_result(request, attempt_id):
    """
    Renders game attempt summary page.
    Hydrates question explanations directly from Question model if missing from log.
    """
    attempt = get_object_or_404(GameAttempt, id=attempt_id)

    hydrated_log = []
    for raw_item in attempt.attempt_log:
        item = dict(raw_item)
        if not item.get('explanation'):
            q_obj = None
            if item.get('question_id'):
                q_obj = Question.objects.filter(id=item['question_id']).first()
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
