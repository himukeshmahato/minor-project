# QuizFall · part3

QuizFall turns study notes into a falling-answer game. This branch builds on the Django project in `part2`. Signed-out visitors can play only the fixed demo test (10 questions, 3 lives and normal speed). Sign in to access profile settings, custom games, saved notes and progress. In the profile menu, configure Gemini, Groq or Mistral with your own API key and choose a study note (PDF, PNG, JPEG or WebP). Choose the number of questions, lives and speed before you start.

Move the basket with the arrow keys, A/D, the on-screen controls or a tap on the board. Space or P pauses the game. A correct catch earns ten points. Wrong and missed answers cost a life. Accuracy uses questions attempted. Review the answers and explanations when the round ends.

## Upgrade an existing installation

1. Back up the existing database and media. Keep the same database location. The default is `db.sqlite3` in the project root. Set `QUIZFALL_DB_PATH` if the existing SQLite file lives elsewhere.
2. Check out `part3`. Keep the existing Google client ID, email, and portfolio settings in the deployment environment. Set a fresh persistent `DJANGO_SECRET_KEY` for production. Replacing the old signing key signs existing sessions out once. Account and quiz rows remain in the database.
3. Install dependencies, apply the additive `quiz.0002_game_attempt` migration and collect static assets. Run the migration against the database used by the running service.
4. Start the app and verify sign-in, an existing quiz, a new round and the progress screen before switching production traffic.

## Run locally

Use Python 3.12 or newer. Create and activate a virtual environment, then run these commands from the project root.

```sh
python -m pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py runserver
```

Open [the arcade](http://127.0.0.1:8000/quiz/upload/). The server reads a local, ignored `.env` file. Deployment environment variables take precedence.

## Sign-in and configuration

- `GOOGLE_CLIENT_ID` is the existing Google **web** client ID. The Google Identity Services button posts an ID token to `/quiz/login/google/`. Django verifies the token with Google's library and the configured audience. The existing user is matched by verified email. No OAuth client secret or visitor API key belongs in the repository.
- Keep the exact browser origin in the Google client's authorized JavaScript origins, including the scheme and port. For the existing Render domain, use `https://pdftogame.onrender.com` if that is the domain serving the application. Local tests use `http://127.0.0.1:8000` or `http://localhost:8000` according to the URL you actually open.
- Password login and registration keep their previous routes. Email codes use `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and `DEFAULT_FROM_EMAIL`. Port 465 uses SSL and 587 uses STARTTLS.
- Portfolio SSO uses the existing `SUPABASE_URL`, `SUPABASE_ANON_KEY` and shared portfolio cookie. Use only a public publishable key.
- `DJANGO_SECRET_KEY` (or `SECRET_KEY`) must stay stable across workers and redeploys. Without one, the local installation generates an ignored signing key in `tmp/`. Set `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS` as comma-separated values for extra deployments. Set `DJANGO_SECURE_COOKIES=true` on HTTPS. Debug is off by default.

## Hosting

Keep the existing Django entry point. Build with `python -m pip install -r requirements.txt && python manage.py collectstatic --noinput`. Run `python manage.py migrate --noinput` against persistent storage before starting `gunicorn quizfall.wsgi:application --timeout 90`. SQLite needs a persistent volume for account and quiz history to survive redeploys. Preserve the current database before changing any paths. Never commit a live database or secrets.

## Data and compatibility

- Existing `/quiz/upload/` multipart POSTs and original `/quiz/game/play/<id>/` and question API URLs remain available. The new interface uses the same database and access rules. It opens recent saved decks from **My notes**.
- New uploads are limited to 8 MB. Text extraction reads up to 100 pages or 65,000 characters. Image input uses Gemini or Mistral. PDFs with no text require Gemini. The new generator stores the questions and title only. It can try another configured provider on failure. These calls can incur provider charges. Visitor keys are request-scoped.
- The server grades real rounds from stored questions. The dashboard shows the most recent 100 accessible rounds and up to 100 decks. Signed-in demo scores stay in local storage. Signed-out demo results are shown only for the current round and are not saved. Guests cannot generate, replay personal notes, save scores or access private APIs. Existing guest records are retained; signing in is required for access.
- Deleting a deck removes its questions, related results and any original file after confirmation. Legacy uploads use the original storage behavior.

## Verification

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test quiz
```

The automated tests use simulated provider responses and email delivery. Verify live Google sign-in, SMTP, SSO and generation with your deployment configuration.

## Code map

| File | Responsibility |
| --- | --- |
| `quiz/arcade.py` | Deck visibility, game history and answer grading |
| `quiz/generation.py` | Document extraction, provider requests and question validation |
| `quiz/auth_views.py` | Google, password and email-code authentication |
| `templates/quiz/arcade.html` | Django session, route and CSRF integration |
| `static/js/arcade.js` | Browser gameplay, lobby, review and progress |
| `static/css/arcade.css` | Responsive layout and touch controls |
