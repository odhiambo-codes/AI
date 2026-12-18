from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from .models import Plan, Subscription

class RegistrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        Plan.objects.create(name="NEXORA FREE", code="free", daily_message_limit=15)

    def test_registration_creates_free_subscription(self):
        response = self.client.post("/api/auth/register/", {
            "username": "tester", "email": "tester@example.com", "password": "StrongPass123"
        }, format="json")
        self.assertEqual(response.status_code, 201)
        user = get_user_model().objects.get(username="tester")
        self.assertEqual(user.subscription.plan.code, "free")
        self.assertIn("token", response.data)
