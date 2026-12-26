import hashlib
import secrets
import time

from django.conf import settings
from django.contrib.auth import get_user_model, login
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_POST
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.id_token import verify_oauth2_token

User = get_user_model()


def _user_for_email(email):
    email = email.strip().lower()
    user = User.objects.filter(email__iexact=email).first()
    if user:
        return user
    base = email.split("@")[0][:140] or "user"
    username = base
    suffix = 1
    while User.objects.filter(username=username).exists():
        suffix += 1
        username = f"{base}{suffix}"
    return User.objects.create_user(username=username, email=email)


@never_cache
def login_page(request):
    if request.user.is_authenticated:
        return redirect("quiz:upload")
    form = AuthenticationForm()
    for field in form.fields.values():
        field.widget.attrs.update({"class": "form-input"})
    form.fields["username"].label = "Email or username"
    return render(
        request,
        "registration/login.html",
        {
            "form": form,
            "google_client_id": settings.GOOGLE_CLIENT_ID,
        },
    )


@require_POST
@csrf_protect
@sensitive_post_parameters("password")
def password_login(request):
    identifier = request.POST.get("username", "").strip()
    password = request.POST.get("password", "")
    user = (
        User.objects.filter(email__iexact=identifier).first()
        or User.objects.filter(username=identifier).first()
    )
    if user and user.check_password(password) and user.is_active:
        login(request, user)
        return redirect("quiz:upload")
    form = AuthenticationForm(data=request.POST)
    form.is_valid()
    for field in form.fields.values():
        field.widget.attrs.update({"class": "form-input"})
    form.fields["username"].label = "Email or username"
    return render(
        request,
        "registration/login.html",
        {
            "form": form,
            "google_client_id": settings.GOOGLE_CLIENT_ID,
            "error": "Email/username or password is wrong.",
        },
    )


@require_POST
@csrf_protect
@sensitive_post_parameters("credential")
@sensitive_variables()
def google_login(request):
    credential = request.POST.get("credential", "")
    if not settings.GOOGLE_CLIENT_ID or not credential:
        return JsonResponse(
            {"ok": False, "error": "Google login is not ready."}, status=400
        )
    try:
        data = verify_oauth2_token(
            credential, Request(), audience=settings.GOOGLE_CLIENT_ID
        )
    except TransportError:
        return JsonResponse(
            {"ok": False, "error": "Google is temporarily unavailable. Please retry."},
            status=502,
        )
    except (GoogleAuthError, ValueError):
        return JsonResponse(
            {"ok": False, "error": "Google sign-in could not be verified."}, status=400
        )
    email = str(data.get("email") or "").strip().lower()
    if (
        data.get("aud") != settings.GOOGLE_CLIENT_ID
        or data.get("email_verified") is not True
        or not email
    ):
        return JsonResponse(
            {"ok": False, "error": "A verified Google email is required."}, status=400
        )
    if User.objects.filter(email__iexact=email).count() > 1:
        return JsonResponse(
            {"ok": False, "error": "Use your username to sign in to this account."},
            status=409,
        )
    user = _user_for_email(email)
    if not user.is_active:
        return JsonResponse(
            {"ok": False, "error": "This account is unavailable."}, status=403
        )
    if data.get("given_name") and not user.first_name:
        user.first_name = data["given_name"][:150]
        user.save(update_fields=["first_name"])
    login(request, user)
    return JsonResponse({"ok": True, "next": reverse("quiz:upload")})


@require_POST
@csrf_protect
def send_otp(request):
    email = request.POST.get("email", "").strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse(
            {"ok": False, "error": "Enter a correct email."}, status=400
        )
    if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
        return JsonResponse(
            {"ok": False, "error": "Email code is not ready yet."}, status=503
        )
    if time.time() - request.session.get("otp_sent", 0) < 60:
        return JsonResponse(
            {
                "ok": False,
                "error": "Please wait a minute before requesting another code.",
            },
            status=429,
        )
    code = f"{secrets.randbelow(1000000):06d}"
    try:
        send_mail(
            "Your QuizFall login code",
            f"Your QuizFall login code is {code}. It works for 10 minutes.",
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False,
        )
    except (OSError, ValueError) as e:
        return JsonResponse(
            {"ok": False, "error": f"Code email could not send: {type(e).__name__}: {e}"}, status=502
        )
    request.session["otp_email"] = email
    request.session["otp_hash"] = hashlib.sha256(f"{email}:{code}".encode()).hexdigest()
    request.session["otp_expires"] = int(time.time()) + 600
    request.session["otp_attempts"] = 0
    request.session["otp_sent"] = int(time.time())
    return JsonResponse({"ok": True})


@require_POST
@csrf_protect
@sensitive_post_parameters("code", "password")
@sensitive_variables()
def verify_otp(request):
    email = request.POST.get("email", "").strip().lower()
    code = request.POST.get("code", "").strip()
    password = request.POST.get("password", "")
    if request.session.get("otp_email") != email:
        return JsonResponse({"ok": False, "error": "Send a code first."}, status=400)
    if int(request.session.get("otp_expires", 0)) < int(time.time()):
        return JsonResponse(
            {"ok": False, "error": "Code expired. Send a new code."}, status=400
        )
    attempts = int(request.session.get("otp_attempts", 0)) + 1
    request.session["otp_attempts"] = attempts
    if attempts > 5:
        return JsonResponse(
            {"ok": False, "error": "Too many tries. Send a new code."}, status=429
        )
    expected = request.session.get("otp_hash", "")
    actual = hashlib.sha256(f"{email}:{code}".encode()).hexdigest()
    if not secrets.compare_digest(expected, actual):
        return JsonResponse({"ok": False, "error": "Code is wrong."}, status=400)
    if password and len(password) < 8:
        return JsonResponse(
            {"ok": False, "error": "Password must be at least 8 characters."},
            status=400,
        )
    if User.objects.filter(email__iexact=email).count() > 1:
        return JsonResponse(
            {"ok": False, "error": "Use your username to sign in."}, status=409
        )
    user = _user_for_email(email)
    if not user.is_active:
        return JsonResponse(
            {"ok": False, "error": "This account is unavailable."}, status=403
        )
    if password:
        user.set_password(password)
        user.save(update_fields=["password"])
    for key in ("otp_email", "otp_hash", "otp_expires", "otp_attempts"):
        request.session.pop(key, None)
    login(request, user)
    return JsonResponse({"ok": True, "next": reverse("quiz:upload")})
