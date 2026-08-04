"""
Quiz Views Module (`views.py`)

Handles PDF file upload processing, text extraction, asynchronous background 
MCQ generation, user registration/authentication, and subject/chapter management.
"""
# pyrefly: ignore [missing-import]
from django.shortcuts import render, redirect, get_object_or_404
# pyrefly: ignore [missing-import]
import json
# pyrefly: ignore [missing-import]
from django.contrib.auth import login, logout, authenticate
# pyrefly: ignore [missing-import]
from django.contrib.auth.decorators import login_required
# pyrefly: ignore [missing-import]
from django.contrib.auth.forms import AuthenticationForm
# pyrefly: ignore [missing-import]
from .forms import PDFDocumentForm, UserRegisterForm
from .models import PDFDocument, TextChunk, Question
# pyrefly: ignore [missing-import]
from .utils import extract_text_from_pdf, chunk_text
# pyrefly: ignore [missing-import]
from .ai_generator import generate_questions_from_chunk, get_available_models
# pyrefly: ignore [missing-import]
import os
# pyrefly: ignore [missing-import]
import threading
# pyrefly: ignore [missing-import]
from django.db import connection
# pyrefly: ignore [missing-import]
from django.http import JsonResponse

# ─────────────────────────────────────────────────────────────────────────────
# 1. ASYNCHRONOUS BACKGROUND QUESTION GENERATOR
# Threaded worker function generating questions for remaining text chunks
# ─────────────────────────────────────────────────────────────────────────────

def _bg_generate_questions(pdf_id, chunks, preferred_model="auto"):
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
            result = generate_questions_from_chunk(c_text, number_of_questions=15, preferred_model=preferred_model)
            ai_questions = result["questions"]
            for q_data in ai_questions:
                correct_ans = q_data.get("correct_answer") or q_data.get("answer") or q_data.get("Correct_Answer") or q_data.get("Answer")
                q_text = q_data.get("question") or q_data.get("Question")
                opts = q_data.get("options") or q_data.get("Options") or {}
                
                if not correct_ans or not q_text:
                    print(f"DEBUG: Skipping invalid question format in BG: {q_data}")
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

# ─────────────────────────────────────────────────────────────────────────────
# 2. PDF UPLOAD & QUESTION GENERATION PIPELINE
# Handles PDF upload, synchronous quick-start MCQ generation, and thread dispatching
# ─────────────────────────────────────────────────────────────────────────────

def upload_pdf(request):
    if request.method == 'POST':
        form = PDFDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            pdf_doc = form.save(commit=False)
            if request.user.is_authenticated:
                pdf_doc.user = request.user
            pdf_doc.save()

            # Get selected model from form
            preferred_model = request.POST.get('llm_model', 'auto')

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
                result = generate_questions_from_chunk(first_chunk_text, number_of_questions=5, preferred_model=preferred_model)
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
                        print(f"DEBUG: Skipping invalid question format in SYNC: {q_data}")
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

            # 2. START BACKGROUND THREAD FOR REMAINING CHUNKS (up to 4 more)
            remaining_chunks = chunks[1:5]
            if remaining_chunks:
                bg_thread = threading.Thread(target=_bg_generate_questions, args=(pdf_doc.id, remaining_chunks, preferred_model))
                bg_thread.daemon = True
                bg_thread.start()

            # Store AI message in session to show on the game page
            if ai_message:
                request.session['ai_message'] = ai_message

            # Redirect immediately if at least some questions are likely being created
            return redirect('game:play', pdf_id=pdf_doc.id)
    else:
        form = PDFDocumentForm()
    
    # Fetch unique subjects and chapters for the user to populate the dropdowns
    existing_subjects = []
    existing_chapters = {}
    if request.user.is_authenticated:
        user_pdfs = PDFDocument.objects.filter(user=request.user)
        for pdf in user_pdfs:
            if pdf.subject not in existing_subjects:
                existing_subjects.append(pdf.subject)
                existing_chapters[pdf.subject] = []
            if pdf.title not in existing_chapters[pdf.subject]:
                existing_chapters[pdf.subject].append(pdf.title)
                
    import json
    
    available_models = get_available_models()
    return render(request, 'quiz/upload.html', {
        'form': form, 
        'available_models': available_models,
        'existing_subjects': existing_subjects,
        'existing_chapters_json': json.dumps(existing_chapters)
    })


# ─────────────────────────────────────────────────────────────────────────────
# 3. USER AUTHENTICATION VIEWS
# Handles user registration, login styling, and session logout
# ─────────────────────────────────────────────────────────────────────────────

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


# ─────────────────────────────────────────────────────────────────────────────
# 4. SUBJECT & CHAPTER MANAGEMENT APIs
# REST API endpoints for renaming and deleting subjects and PDF chapters
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def api_edit_subject(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        old_name = data.get('old_name')
        new_name = data.get('new_name')
        PDFDocument.objects.filter(user=request.user, subject=old_name).update(subject=new_name)
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def api_delete_subject(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        subject = data.get('subject')
        PDFDocument.objects.filter(user=request.user, subject=subject).delete()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def api_edit_chapter(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        subject = data.get('subject')
        old_title = data.get('old_title')
        new_title = data.get('new_title')
        PDFDocument.objects.filter(user=request.user, subject=subject, title=old_title).update(title=new_title)
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@login_required
def api_delete_chapter(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        subject = data.get('subject')
        title = data.get('title')
        PDFDocument.objects.filter(user=request.user, subject=subject, title=title).delete()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)
