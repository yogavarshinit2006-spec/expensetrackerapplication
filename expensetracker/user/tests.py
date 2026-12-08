from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.urls import reverse

User = get_user_model()


class UserAccountTests(TestCase):
    def test_empty_registration_shows_required_field_errors(self):
        response = self.client.post(reverse("user:register"), {})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.")

    def test_registration_creates_account_and_signs_user_in(self):
        response = self.client.post(
            reverse("user:register"),
            {
                "username": "sam",
                "first_name": "Sam",
                "last_name": "Lee",
                "email": "sam@example.com",
                "password1": "StrongPass!925",
                "password2": "StrongPass!925",
            },
        )

        self.assertRedirects(response, reverse("user:home"))
        self.assertTrue(self.client.session.get("_auth_user_id"))
        self.assertTrue(User.objects.filter(username="sam", email="sam@example.com").exists())

    def test_registration_rejects_duplicate_email_case_insensitively(self):
        User.objects.create_user(
            username="existing",
            email="sam@example.com",
            password="StrongPass!925",
        )

        response = self.client.post(
            reverse("user:register"),
            {
                "username": "another",
                "email": "SAM@example.com",
                "password1": "StrongPass!925",
                "password2": "StrongPass!925",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "An account with this email address already exists.")
        self.assertFalse(User.objects.filter(username="another").exists())

    def test_profile_requires_authentication_and_updates_current_user(self):
        profile_url = reverse("user:profile")
        response = self.client.get(profile_url)
        self.assertRedirects(response, f"{reverse('user:login')}?next={profile_url}")

        user = User.objects.create_user(
            username="sam",
            email="sam@example.com",
            password="StrongPass!925",
        )
        self.client.force_login(user)
        response = self.client.post(
            reverse("user:profile_edit"),
            {
                "first_name": "Sammy",
                "last_name": "Lee",
                "email": "sammy@example.com",
            },
        )

        self.assertRedirects(response, reverse("user:profile"))
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Sammy")
        self.assertEqual(user.email, "sammy@example.com")

    def test_password_change_keeps_session_active(self):
        user = User.objects.create_user(
            username="sam",
            email="sam@example.com",
            password="StrongPass!925",
        )
        self.client.force_login(user)

        response = self.client.post(
            reverse("user:password_change"),
            {
                "old_password": "StrongPass!925",
                "new_password1": "AnEvenStronger!926",
                "new_password2": "AnEvenStronger!926",
            },
        )

        self.assertRedirects(response, reverse("user:password_change_done"))
        self.assertTrue(self.client.session.get("_auth_user_id"))
        user.refresh_from_db()
        self.assertTrue(user.check_password("AnEvenStronger!926"))

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_password_reset_email_link_resets_account_password(self):
        user = User.objects.create_user(
            username="sam",
            email="sam@example.com",
            password="StrongPass!925",
        )
        response = self.client.post(
            reverse("user:password_reset"),
            {"email": "sam@example.com"},
        )
        self.assertRedirects(response, reverse("user:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)

        reset_url = next(
            line for line in mail.outbox[0].body.splitlines()
            if line.startswith("http://")
        )
        reset_path = reset_url.replace("http://testserver", "")
        reset_page = self.client.get(reset_path, follow=True)
        response = self.client.post(
            reset_page.request["PATH_INFO"],
            {
                "new_password1": "ResetPassword!926",
                "new_password2": "ResetPassword!926",
            },
        )

        self.assertRedirects(response, reverse("user:password_reset_complete"))
        user.refresh_from_db()
        self.assertTrue(user.check_password("ResetPassword!926"))
