import requests
from django.conf import settings
from django.contrib.auth import get_user_model, login

User = get_user_model()


class PortfolioSSOMiddleware:
    """If user logged in on mukeshmahato369.com.np, log them in here too.

    Portfolio sets sb_access_token cookie on .mukeshmahato369.com.np domain.
    We verify it with Supabase Auth and create/login matching Django user.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            token = request.COOKIES.get("sb_access_token", "")
            if token and settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY:
                try:
                    response = requests.get(
                        f"{settings.SUPABASE_URL}/auth/v1/user",
                        headers={
                            "apikey": settings.SUPABASE_ANON_KEY,
                            "Authorization": f"Bearer {token}",
                        },
                        timeout=8,
                    )
                    data = response.json() if response.status_code == 200 else {}
                except requests.RequestException:
                    data = {}
                email = (data.get("email") or "").strip().lower()
                if email:
                    user = User.objects.filter(email__iexact=email).first()
                    if not user:
                        base = email.split("@")[0][:140] or "user"
                        username = base
                        suffix = 1
                        while User.objects.filter(username=username).exists():
                            suffix += 1
                            username = f"{base}{suffix}"
                        user = User.objects.create_user(username=username, email=email)
                    login(request, user)
        return self.get_response(request)
