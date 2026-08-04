"""
Learner Feedback Module (`feedback.py`)

Handles:
- Submission of user feedback regarding chapter question quality and difficulty
"""

import json
# pyrefly: ignore [missing-import]
from django.http import JsonResponse
# pyrefly: ignore [missing-import]
from django.views.decorators.csrf import csrf_exempt
from quiz.models import PDFDocument
from game.models import LearnerFeedback


@csrf_exempt
def submit_feedback(request):
    """
    API endpoint to record learner feedback for question quality and difficulty adjustment.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            chapter_id = data.get('chapter_id')
            quality = data.get('quality') or 'Good'
            comments = data.get('comments', '')
            
            chapter = None
            if chapter_id and str(chapter_id).isdigit():
                chapter = PDFDocument.objects.filter(id=int(chapter_id)).first()
                
            LearnerFeedback.objects.create(
                user=request.user if request.user.is_authenticated else None,
                chapter=chapter,
                quality=quality,
                comments=comments
            )
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'})
