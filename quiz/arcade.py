"""Web arcade built on the existing QuizFall users, documents and questions."""

import json
from functools import wraps

from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_POST

from . import views
from .ai_generator import ALL_MODELS
from .forms import PDFDocumentForm
from .generation import GenerationError, generate_questions
from .models import GameAttempt, PDFDocument, Question


def account_required(view):
    """Protect private JSON endpoints, including older game clients."""

    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Sign in to continue."}, status=401)
        return view(request, *args, **kwargs)

    return guarded


def documents(request):
    if not request.user.is_authenticated:
        return PDFDocument.objects.none()
    allowed = Q(user__isnull=True, pk__in=request.session.get("owned_pdf_ids", []))
    if request.user.is_authenticated:
        allowed |= Q(user=request.user)
    return PDFDocument.objects.filter(allowed).order_by("-uploaded_at")


def deck_info(pdf):
    return {
        "id": str(pdf.pk),
        "title": pdf.title,
        "count": pdf.question_count
        if hasattr(pdf, "question_count")
        else pdf.questions.count(),
        "url": reverse("quiz:get_questions", args=[pdf.pk]),
        "created": int(pdf.uploaded_at.timestamp() * 1000),
    }


def attempt_info(attempt):
    logs = attempt.answers
    correct = sum(row["status"] == "Correct" for row in logs)
    missed = sum(row["status"] == "Missed" for row in logs)
    return {
        "id": str(attempt.pk),
        "deckId": str(attempt.pdf_id),
        "title": attempt.pdf.title,
        "created": int(attempt.created_at.timestamp() * 1000),
        "logs": logs,
        "score": correct * 10,
        "lives": attempt.lives_left,
        "total": attempt.total,
        "correct": correct,
        "missed": missed,
        "wrong": len(logs) - correct - missed,
        "accuracy": round(100 * correct / len(logs)) if logs else 0,
        "attempted": len(logs),
    }


@never_cache
@require_http_methods(["GET", "POST"])
def home(request):
    # Older clients continue posting the original multipart form to this URL.
    if request.method == "POST":
        if not request.user.is_authenticated:
            return redirect("quiz:login")
        return views.upload_pdf(request)
    pdfs = documents(request)
    attempts = GameAttempt.objects.filter(pdf__in=pdfs).select_related("pdf")
    if request.user.is_authenticated:
        attempts = attempts.filter(user=request.user)
    else:
        attempts = attempts.filter(user__isnull=True)
    initial = {
        "decks": [
            deck_info(pdf)
            for pdf in pdfs.annotate(question_count=Count("questions"))[:100]
        ],
        "attempts": [attempt_info(a) for a in attempts[:100]],
        "models": ALL_MODELS if request.user.is_authenticated else [],
        "authenticated": request.user.is_authenticated,
        "account": str(request.user.pk) if request.user.is_authenticated else "guest",
    }
    return render(request, "quiz/arcade.html", {"initial": initial})


@never_cache
@require_POST
@sensitive_post_parameters("gemini_api_key", "groq_api_key", "mistral_api_key")
@sensitive_variables()
@account_required
def generate(request):
    form = PDFDocumentForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse(
            {"error": "Enter a title and choose a valid note."}, status=400
        )
    count = request.POST.get("count", "10")
    if count not in {"10", "20", "30", "50"}:
        return JsonResponse({"error": "Invalid question count."}, status=400)
    try:
        rows, model = generate_questions(
            form.cleaned_data["file"], request.POST, int(count)
        )
    except GenerationError as error:
        return JsonResponse({"error": str(error)}, status=422)
    # Store the generated deck only. Uploaded bytes and keys are request-scoped.
    with transaction.atomic():
        pdf = PDFDocument.objects.create(
            title=form.cleaned_data["title"], user=request.user, file=""
        )
        Question.objects.bulk_create([Question(pdf=pdf, **row) for row in rows])
    return JsonResponse({"deck": deck_info(pdf), "model": model}, status=201)


@never_cache
@require_POST
@account_required
def remove(request):
    pk = request.POST.get("id", "")
    if not pk.isdecimal() or len(pk) > 18:
        return JsonResponse({"error": "Invalid note."}, status=400)
    pdf = get_object_or_404(documents(request), pk=int(pk))
    with transaction.atomic():
        if pdf.file:
            storage, name = pdf.file.storage, pdf.file.name
            transaction.on_commit(lambda: storage.delete(name))
        pdf.delete()
    return JsonResponse({"ok": True})


def grade(pdf, body):
    """Use stored answers. Scores, identities and explanations never come from clients."""
    answers = body["answers"]
    total = body["total"]
    lives = body["lives"]
    if type(total) is not int or not 1 <= total <= min(50, pdf.questions.count()):
        raise ValueError
    if type(lives) is not int or lives not in (3, 5, 7):
        raise ValueError
    if not isinstance(answers, list) or not 1 <= len(answers) <= total:
        raise ValueError
    indexed = pdf.questions.in_bulk()
    logs = []
    for entry in answers:
        qid = entry["id"]
        selected = entry["selected"]
        if not lives or type(qid) is not int or qid not in indexed:
            raise ValueError
        q = indexed.pop(qid)
        options = [q.option_a, q.option_b, q.option_c, q.option_d]
        if selected is not None and (
            type(selected) is not int or selected not in range(4)
        ):
            raise ValueError
        correct = list("ABCD").index(q.correct_answer.strip().upper())
        status = (
            "Correct"
            if selected == correct
            else "Missed"
            if selected is None
            else "Wrong"
        )
        if selected != correct:
            lives -= 1
        logs.append(
            {
                "question": q.question_text,
                "selected": options[selected] if selected is not None else None,
                "correct": options[correct],
                "explanation": q.explanation or "",
                "status": status,
            }
        )
    if len(logs) < total and lives:
        raise ValueError
    return logs, lives


@never_cache
@require_POST
@account_required
def score(request):
    try:
        body = json.loads(request.body)
        pk = body["pdf_id"]
        if type(pk) is not int or not 0 < pk < 2**63:
            raise ValueError
        pdf = get_object_or_404(documents(request), pk=pk)
        logs, lives = grade(pdf, body)
    except (KeyError, ValueError, TypeError):
        return JsonResponse(
            {"error": "Invalid round. Reload your quiz and try again."}, status=400
        )
    attempt = GameAttempt.objects.create(
        pdf=pdf,
        user=request.user,
        total=body["total"],
        lives_left=lives,
        answers=logs,
    )
    return JsonResponse(attempt_info(attempt), status=201)
