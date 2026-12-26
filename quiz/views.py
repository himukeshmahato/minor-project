from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from .forms import PDFDocumentForm, UserRegisterForm
from .models import PDFDocument, TextChunk, Question
from .utils import extract_text_from_pdf, chunk_text
from .ai_generator import ALL_MODELS, generate_questions_from_chunk, get_available_models
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.cache import never_cache
from django.db.models import Q
import threading
from django.db import connection
from django.http import JsonResponse

@sensitive_variables("api_keys")
def _bg_generate_questions(pdf_id, chunks, preferred_model="auto", api_keys=None):
    """Background task to generate questions for the remaining chunks."""
    try:
        # Re-fetch the PDF in this thread
        from .models import PDFDocument, TextChunk, Question
        pdf_doc = PDFDocument.objects.get(id=pdf_id)
        
        for index, c_text in enumerate(chunks):
            chunk = TextChunk.objects.create(
                pdf=pdf_doc,
                chunk_number=index + 2, # +2 because index starts at 0 and chunk 1 is sync
                chunk_text=c_text
            )
            
            # Request 15 questions per chunk
            result = generate_questions_from_chunk(c_text, number_of_questions=15, preferred_model=preferred_model, api_keys=api_keys)
            ai_questions = result["questions"]
            for q_data in ai_questions:
                correct_ans = q_data.get("correct_answer") or q_data.get("answer") or q_data.get("Correct_Answer") or q_data.get("Answer")
                q_text = q_data.get("question") or q_data.get("Question")
                opts = q_data.get("options") or q_data.get("Options") or {}
                
                if not correct_ans or not q_text:
                    print("Skipping invalid background question format")
                    continue
                
                Question.objects.create(
                    pdf=pdf_doc,
                    chunk=chunk,
                    question_text=q_text,
                    option_a=opts.get("A", "") or opts.get("a", ""),
                    option_b=opts.get("B", "") or opts.get("b", ""),
                    option_c=opts.get("C", "") or opts.get("c", ""),
                    option_d=opts.get("D", "") or opts.get("d", ""),
                    correct_answer=correct_ans,
                    explanation=q_data.get("explanation") or q_data.get("Explanation", ""),
                    topic=q_data.get("topic") or q_data.get("Topic", "General"),
                    difficulty=q_data.get("difficulty") or q_data.get("Difficulty", "Medium")
                )
    finally:
        connection.close() # Ensure DB connection is closed in thread

@never_cache
@sensitive_post_parameters("gemini_api_key", "groq_api_key", "mistral_api_key")
@sensitive_variables("api_keys")
def upload_pdf(request):
    if request.method == 'POST':
        form = PDFDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            api_keys = {
                provider: request.POST.get(f"{provider}_api_key", "").strip()
                for provider in ("gemini", "groq", "mistral")
            }
            if not any(api_keys.values()):
                return render(request, 'quiz/upload.html', {
                    'form': form, 'available_models': ALL_MODELS,
                    'error': 'Enter at least one of your own API keys.'
                })
            if any(len(key) > 1024 for key in api_keys.values()):
                return render(request, 'quiz/upload.html', {
                    'form': form, 'available_models': ALL_MODELS,
                    'error': 'An API key exceeds the allowed length.'
                })
            preferred_model = request.POST.get('llm_model', 'auto')
            available_ids = {model['id'] for model in get_available_models(api_keys)}
            if preferred_model != 'auto' and preferred_model not in available_ids:
                return render(request, 'quiz/upload.html', {
                    'form': form, 'available_models': ALL_MODELS,
                    'error': 'Choose Auto or provide a key for the selected model.'
                })
            pdf_doc = form.save(commit=False)
            if request.user.is_authenticated:
                pdf_doc.user = request.user
            pdf_doc.save()

            # Process PDF
            text = extract_text_from_pdf(pdf_doc.file.path)
            pdf_doc.extracted_text = text
            pdf_doc.save()

            # Chunk text and generate questions
            chunks = chunk_text(text, max_chars=4000)
            
            # 1. GENERATE FIRST 5 QUESTIONS SYNCHRONOUSLY (Quick Start)
            first_chunk_text = chunks[0] if chunks else ""
            ai_message = ""
            if first_chunk_text:
                chunk = TextChunk.objects.create(
                    pdf=pdf_doc,
                    chunk_number=1,
                    chunk_text=first_chunk_text
                )
                # Quick 5 questions for first chunk
                result = generate_questions_from_chunk(first_chunk_text, number_of_questions=5, preferred_model=preferred_model, api_keys=api_keys)
                ai_questions = result["questions"]
                ai_message = result.get("message", "")
                
                # If the preferred model failed, use whatever model worked for bg too
                if result.get("fallback") and result.get("model_used"):
                    preferred_model = result["model_used"]
                
                for q_data in ai_questions:
                    correct_ans = q_data.get("correct_answer") or q_data.get("answer") or q_data.get("Correct_Answer") or q_data.get("Answer")
                    q_text = q_data.get("question") or q_data.get("Question")
                    opts = q_data.get("options") or q_data.get("Options") or {}
                    
                    if not correct_ans or not q_text:
                        print("Skipping invalid question format")
                        continue
                    
                    Question.objects.create(
                        pdf=pdf_doc,
                        chunk=chunk,
                        question_text=q_text,
                        option_a=opts.get("A", "") or opts.get("a", ""),
                        option_b=opts.get("B", "") or opts.get("b", ""),
                        option_c=opts.get("C", "") or opts.get("c", ""),
                        option_d=opts.get("D", "") or opts.get("d", ""),
                        correct_answer=correct_ans,
                        explanation=q_data.get("explanation") or q_data.get("Explanation", ""),
                        topic=q_data.get("topic") or q_data.get("Topic", "General"),
                        difficulty=q_data.get("difficulty") or q_data.get("Difficulty", "Medium")
                    )

            if not Question.objects.filter(pdf=pdf_doc).exists():
                # Discard the incomplete job; never retain visitor credentials.
                pdf_doc.file.delete(save=False)
                pdf_doc.delete()
                return render(request, 'quiz/upload.html', {
                    'form': form, 'available_models': ALL_MODELS,
                    'error': ai_message or 'No readable text or questions were generated. Check your note and API key.'
                })
            if not request.user.is_authenticated:
                owned_ids = request.session.get('owned_pdf_ids', [])
                request.session['owned_pdf_ids'] = (owned_ids + [pdf_doc.id])[-100:]

            # 2. START BACKGROUND THREAD FOR REMAINING CHUNKS (up to 4 more)
            remaining_chunks = chunks[1:5]
            if remaining_chunks:
                bg_thread = threading.Thread(target=_bg_generate_questions, args=(pdf_doc.id, remaining_chunks, preferred_model, api_keys.copy()))
                bg_thread.daemon = True
                bg_thread.start()

            # Store AI message in session to show on the game page
            if ai_message:
                request.session['ai_message'] = ai_message

            # Redirect immediately if at least some questions are likely being created
            return redirect('quiz:play', pdf_id=pdf_doc.id)
    else:
        form = PDFDocumentForm()
    
    return render(request, 'quiz/upload.html', {'form': form, 'available_models': ALL_MODELS})


def register_user(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('quiz:upload')
    else:
        form = UserRegisterForm()
    return render(request, 'registration/register.html', {'form': form})

def login_user(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('quiz:upload')
    else:
        form = AuthenticationForm()
    # Apply styling classes regardless of method
    for field in form.fields.values():
        field.widget.attrs.update({'class': 'form-input'})
    return render(request, 'registration/login.html', {'form': form})

def logout_user(request):
    logout(request)
    return redirect('quiz:upload')

def _get_accessible_pdf(request, pdf_id):
    # Keep notes and generated quiz data scoped to the uploading visitor.
    allowed = Q(user__isnull=True, id__in=request.session.get('owned_pdf_ids', []))
    if request.user.is_authenticated:
        allowed |= Q(user=request.user)
    return get_object_or_404(PDFDocument, allowed, id=pdf_id)


def play_game(request, pdf_id):
    pdf_doc = _get_accessible_pdf(request, pdf_id)
    ai_message = request.session.pop('ai_message', '')
    return render(request, 'quiz/play.html', {'pdf_id': pdf_id, 'pdf_title': pdf_doc.title, 'ai_message': ai_message})

def get_questions(request, pdf_id):
    pdf_doc = _get_accessible_pdf(request, pdf_id)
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
