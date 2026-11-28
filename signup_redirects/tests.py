"""Regression coverage for the PostgreSQL ranges and signup redirect views."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, transaction
from django.test import TestCase
from django.urls import reverse

from .models import SignupRedirect


class SignupRedirectTests(TestCase):
    """Exercise the database driver, range constraint, templates, and admin."""

    @classmethod
    def setUpTestData(cls):
        # Match PostgreSQL's date conversion in the active() query.
        with connection.cursor() as cursor:
            cursor.execute("SELECT CURRENT_DATE")
            cls.today = cursor.fetchone()[0]
        cls.tomorrow = cls.today + timedelta(days=1)
        cls.active = SignupRedirect.objects.create(
            name="Active signup",
            origin="active",
            target="https://example.com/active",
            duration=(cls.today, cls.tomorrow),
        )
        cls.expired = SignupRedirect.objects.create(
            name="Expired signup",
            origin="expired",
            target="https://example.com/expired",
            duration=(cls.today - timedelta(days=2), cls.today),
        )
        cls.future = SignupRedirect.objects.create(
            name="Future signup",
            origin="future",
            target="https://example.com/future",
            duration=(cls.tomorrow, cls.tomorrow + timedelta(days=1)),
        )
        cls.admin_user = get_user_model().objects.create_superuser(
            username="compatibility-admin", email="admin@example.com", password=None
        )

    def test_date_range_round_trip(self):
        self.active.refresh_from_db()
        self.assertEqual(self.active.duration.lower, self.today)
        self.assertEqual(self.active.duration.upper, self.tomorrow)
        self.assertEqual(self.active.duration.bounds, "[)")

    def test_active_query_respects_date_boundaries(self):
        self.assertQuerySetEqual(SignupRedirect.objects.active(), [self.active])

    def test_overlapping_dates_for_same_origin_are_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            SignupRedirect.objects.create(
                name="Conflicting signup",
                origin=self.active.origin,
                target="https://example.com/conflict",
                duration=(self.today, self.tomorrow),
            )

    def test_adjacent_dates_for_same_origin_are_allowed(self):
        redirect = SignupRedirect.objects.create(
            name="Next signup",
            origin=self.active.origin,
            target="https://example.com/next",
            duration=(self.tomorrow, self.tomorrow + timedelta(days=1)),
        )
        redirect.refresh_from_db()
        self.assertEqual(redirect.duration.lower, self.tomorrow)
        self.assertQuerySetEqual(SignupRedirect.objects.active(), [self.active])

    def test_overlapping_dates_for_different_origins_are_allowed(self):
        redirect = SignupRedirect.objects.create(
            name="Another signup",
            origin="another",
            target="https://example.com/another",
            duration=(self.today, self.tomorrow),
        )
        self.assertCountEqual(SignupRedirect.objects.active(), [self.active, redirect])

    def test_index_renders_only_active_signups(self):
        response = self.client.get(reverse("redirects:active"))
        self.assertContains(response, self.active.name)
        self.assertContains(response, self.active.target)
        self.assertNotContains(response, self.expired.name)
        self.assertNotContains(response, self.future.name)
        self.assertTemplateUsed(response, "signup_redirects/active.html")

    def test_empty_index_renders(self):
        SignupRedirect.objects.all().delete()
        response = self.client.get(reverse("redirects:active"))
        self.assertContains(response, "Neprebieha žiadne prihlasovanie")

    def test_active_slug_redirects_temporarily(self):
        response = self.client.get(
            reverse("redirects:redirect", args=[self.active.origin])
        )
        self.assertRedirects(
            response, self.active.target, status_code=302, fetch_redirect_response=False
        )

    def test_missing_or_inactive_slug_returns_to_index_with_warning(self):
        for origin in ["missing", self.expired.origin, self.future.origin]:
            with self.subTest(origin=origin):
                response = self.client.get(
                    reverse("redirects:redirect", args=[origin]), follow=True
                )
                self.assertRedirects(response, reverse("redirects:active"))
                self.assertContains(response, "práve neprebieha žiadne prihlasovanie")
                self.assertContains(response, "alert-warning")

    def test_admin_list_and_range_form_render(self):
        self.client.force_login(self.admin_user)
        urls = [
            reverse("admin:signup_redirects_signupredirect_changelist"),
            reverse(
                "admin:signup_redirects_signupredirect_change", args=[self.active.pk]
            ),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), self.active.name)

    def test_admin_can_save_a_date_range(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(
            reverse("admin:signup_redirects_signupredirect_add"),
            {
                "name": "Admin signup",
                "origin": "admin-signup",
                "target": "https://example.com/admin",
                "duration_0": self.today.isoformat(),
                "duration_1": self.tomorrow.isoformat(),
                "_save": "Save",
            },
        )
        self.assertRedirects(
            response, reverse("admin:signup_redirects_signupredirect_changelist")
        )
        redirect = SignupRedirect.objects.get(origin="admin-signup")
        self.assertEqual(redirect.duration.lower, self.today)
        self.assertEqual(redirect.duration.upper, self.tomorrow)
