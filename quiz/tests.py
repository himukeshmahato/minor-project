"""No live OAuth tokens, API keys, mail servers, or provider charges required."""

import json
from unittest.mock import patch

import fitz
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from google.auth.exceptions import TransportError

from .generation import parse_questions
from .models import GameAttempt, PDFDocument, Question

User = get_user_model()
ROW = {
    "question": "Which service resolves domain names?",
    "options": ["FTP", "DNS", "SSH", "HTTP"],
    "answer": "B",
    "explanation": "DNS maps names to addresses.",
}


def sample_file():
    with fitz.open() as pdf:
        pdf.new_page().insert_text((50, 70), "DNS maps names to addresses.")
        return SimpleUploadedFile("lesson.pdf", pdf.tobytes(), "application/pdf")


@override_settings(GOOGLE_CLIENT_ID="unit-test.apps.googleusercontent.com")
class AccountTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "learner", "student@example.com", "test-only-123"
        )
        self.endpoint = reverse("quiz:google_login")
        self.claims = {
            "aud": "unit-test.apps.googleusercontent.com",
            "email": "STUDENT@example.com",
            "email_verified": True,
        }

    def test_login_template(self):
        response = self.client.get(reverse("quiz:login"))
        self.assertContains(response, self.claims["aud"])
        self.assertContains(response, self.endpoint)

    @patch("quiz.auth_views.verify_oauth2_token")
    def test_google_reuses_existing_user(self, verify):
        verify.return_value = self.claims
        result = self.client.post(self.endpoint, {"credential": "test-token"})
        self.assertEqual(result.json(), {"ok": True, "next": "/quiz/upload/"})
        self.assertEqual(verify.call_args.kwargs["audience"], self.claims["aud"])
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)
        self.assertEqual(User.objects.count(), 1)
        self.assertContains(self.client.get(result.json()["next"]), "learner")

    @patch("quiz.auth_views.verify_oauth2_token")
    def test_invalid_google_credentials(self, verify):
        for change in [
            {"aud": "other-client"},
            {"email_verified": False},
            {"email": ""},
        ]:
            verify.return_value = {**self.claims, **change}
            self.assertEqual(
                self.client.post(self.endpoint, {"credential": "invalid"}).status_code,
                400,
            )
        verify.side_effect = ValueError()
        self.assertEqual(
            self.client.post(self.endpoint, {"credential": "expired"}).status_code, 400
        )
        verify.side_effect = TransportError()
        self.assertEqual(
            self.client.post(self.endpoint, {"credential": "test"}).status_code, 502
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    @patch("quiz.auth_views.verify_oauth2_token")
    def test_disabled_user_is_rejected(self, verify):
        self.user.is_active = False
        self.user.save()
        verify.return_value = self.claims
        self.assertEqual(
            self.client.post(self.endpoint, {"credential": "test"}).status_code, 403
        )

    def test_password_login_and_logout(self):
        response = self.client.post(
            reverse("quiz:password_login"),
            {"username": self.user.email, "password": "test-only-123"},
        )
        self.assertRedirects(response, reverse("quiz:upload"))
        self.client.post(reverse("quiz:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    @override_settings(EMAIL_HOST_USER="mailer", EMAIL_HOST_PASSWORD="unit-test")
    @patch("quiz.auth_views.send_mail")
    @patch("quiz.auth_views.secrets.randbelow", return_value=123456)
    def test_code_is_single_use(self, rand, mail):
        fields = {"email": self.user.email}
        self.assertTrue(self.client.post(reverse("quiz:send_otp"), fields).json()["ok"])
        fields["code"] = "123456"
        self.assertTrue(
            self.client.post(reverse("quiz:verify_otp"), fields).json()["ok"]
        )
        self.assertEqual(
            self.client.post(reverse("quiz:verify_otp"), fields).status_code, 400
        )

    def test_login_requires_csrf(self):
        self.assertEqual(
            Client(enforce_csrf_checks=True)
            .post(self.endpoint, {"credential": "test"})
            .status_code,
            403,
        )


class ArcadeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("student")
        self.pdf = PDFDocument.objects.create(
            user=self.user, title="Previous deck", file="older.pdf"
        )
        self.question = Question.objects.create(
            pdf=self.pdf, **parse_questions(json.dumps([ROW]), 1)[0]
        )
        self.client.force_login(self.user)
        self.result = {
            "pdf_id": self.pdf.pk,
            "lives": 3,
            "total": 1,
            "answers": [{"id": self.question.pk, "selected": 1}],
        }

    def submit(self, body):
        return self.client.post(
            reverse("quiz:score"), body, content_type="application/json"
        )

    def test_original_routes_and_saved_deck(self):
        self.assertContains(self.client.get("/quiz/upload/"), "Previous deck")
        self.assertEqual(
            self.client.get(f"/quiz/game/play/{self.pdf.pk}/").status_code, 200
        )
        result = self.client.get(
            f"/quiz/game/api/questions/{self.pdf.pk}/?limit=10"
        ).json()
        self.assertEqual(result["questions"][0]["options"]["B"], "DNS")
        self.assertContains(
            self.client.post("/quiz/upload/", {"file": sample_file(), "title": "New"}),
            "Enter at least one",
        )

    def test_grade_and_replay(self):
        result = self.submit({**self.result, "score": 5000}).json()
        self.assertEqual((result["score"], result["accuracy"]), (10, 100))
        self.assertEqual(result["logs"][0]["correct"], "DNS")
        self.client.logout()
        self.client.force_login(self.user)
        home = self.client.get(reverse("quiz:upload"))
        self.assertEqual(home.context["initial"]["attempts"][0]["score"], 10)

    def test_missed_and_wrong_scores(self):
        for choice, status in [(None, "Missed"), (2, "Wrong")]:
            self.result["answers"][0]["selected"] = choice
            result = self.submit(self.result).json()
            self.assertEqual(result["logs"][0]["status"], status)
            self.assertEqual(result["lives"], 2)
            self.assertEqual(result["score"], 0)

    def test_ownership(self):
        self.submit(self.result)
        self.client.force_login(User.objects.create_user("different"))
        self.assertNotContains(self.client.get("/quiz/upload/"), "Previous deck")
        self.assertEqual(
            self.client.get(
                reverse("quiz:get_questions", args=[self.pdf.pk])
            ).status_code,
            404,
        )
        self.assertEqual(self.submit(self.result).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("quiz:remove"), {"id": self.pdf.pk}).status_code,
            404,
        )
        self.assertTrue(PDFDocument.objects.filter(pk=self.pdf.pk).exists())

    def test_malformed_scores(self):
        for changes in [
            {"total": 50},
            {"lives": 0},
            {"answers": []},
            {"answers": [{"id": 999, "selected": 0}]},
            {"answers": [{"id": self.question.pk, "selected": 8}]},
        ]:
            self.assertEqual(self.submit({**self.result, **changes}).status_code, 400)
        self.assertFalse(GameAttempt.objects.exists())

    @patch("quiz.generation.ask")
    def test_account_pdf_generation_and_isolation(self, ask):
        ask.return_value = json.dumps({"questions": [ROW, ROW]})
        response = self.client.post(
            reverse("quiz:generate"),
            {
                "title": "DNS",
                "file": sample_file(),
                "gemini_api_key": "test-dummy",
                "count": "10",
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertNotContains(response, "test-dummy", status_code=201)
        self.assertNotIn("test-dummy", str(dict(self.client.session)))
        self.assertIn("DNS maps", ask.call_args.args[2])
        deck = response.json()["deck"]
        self.assertEqual(deck["count"], 1)
        self.assertEqual(self.client.get(deck["url"]).status_code, 200)
        self.assertEqual(Client().get(deck["url"]).status_code, 401)
        self.assertFalse(PDFDocument.objects.get(pk=deck["id"]).file)

    @patch("quiz.generation.ask")
    def test_fallback_keeps_keys_separate(self, ask):
        ask.side_effect = [ValueError("test"), json.dumps({"questions": [ROW]})]
        response = self.client.post(
            reverse("quiz:generate"),
            {
                "title": "Network",
                "file": sample_file(),
                "gemini_api_key": "first",
                "groq_api_key": "second",
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            [call.args[1] for call in ask.call_args_list], ["first", "second"]
        )

    def test_missing_key_and_invalid_file(self):
        for fields in [
            {"file": sample_file()},
            {"file": SimpleUploadedFile("bad.pdf", b"bad"), "groq_api_key": "dummy"},
        ]:
            self.assertEqual(
                self.client.post(
                    reverse("quiz:generate"), {"title": "Test", **fields}
                ).status_code,
                422,
            )
        self.assertEqual(PDFDocument.objects.count(), 1)

    @patch("quiz.generation.ask")
    def test_guest_only_sees_demo_and_cannot_generate(self, ask):
        self.client.logout()
        session = self.client.session
        session["owned_pdf_ids"] = [self.pdf.pk]
        session.save()
        page = self.client.get(reverse("quiz:upload"))
        self.assertEqual(page.context["initial"]["decks"], [])
        self.assertEqual(page.context["initial"]["attempts"], [])
        self.assertEqual(page.context["initial"]["models"], [])
        self.assertFalse(page.context["initial"]["authenticated"])
        self.assertContains(page, "Sign in")
        self.assertNotContains(page, 'data-page="library"')
        self.assertNotContains(page, 'data-page="progress"')
        self.assertNotContains(page, 'id="profile"')
        self.assertNotContains(page, 'id="session"')
        fields = {
            "title": "Guest note",
            "file": sample_file(),
            "gemini_api_key": "dummy-key",
        }
        result = self.client.post(reverse("quiz:generate"), fields)
        self.assertEqual(result.status_code, 401)
        self.assertRedirects(
            self.client.post(reverse("quiz:upload"), {"title": "Guest note"}),
            reverse("quiz:login"),
        )
        ask.assert_not_called()
        self.assertEqual(PDFDocument.objects.count(), 1)

    def test_guest_private_game_endpoints_rejected_even_with_old_session(self):
        self.pdf.user = None
        self.pdf.save()
        self.client.logout()
        session = self.client.session
        session["owned_pdf_ids"] = [self.pdf.pk]
        session.save()
        self.assertEqual(
            self.client.get(reverse("quiz:play", args=[self.pdf.pk])).status_code, 302
        )
        self.assertEqual(
            self.client.get(
                reverse("quiz:get_questions", args=[self.pdf.pk])
            ).status_code,
            401,
        )
        self.assertEqual(self.submit(self.result).status_code, 401)
        self.assertEqual(
            self.client.post(reverse("quiz:remove"), {"id": self.pdf.pk}).status_code,
            401,
        )
        self.assertTrue(PDFDocument.objects.filter(pk=self.pdf.pk).exists())
        self.assertFalse(GameAttempt.objects.exists())

    def test_signed_in_page_retains_profile_and_private_navigation(self):
        page = self.client.get(reverse("quiz:upload"))
        self.assertTrue(page.context["initial"]["authenticated"])
        self.assertTrue(page.context["initial"]["models"])
        self.assertContains(page, 'id="profile"')
        self.assertContains(page, 'data-page="library"')
        self.assertContains(page, 'data-page="progress"')
