from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient
from django.test import TestCase

from airport.models import Crew
from airport.serializers import CrewSerializer

CREW_URL = "/api/airport/crews/"


def sample_crew(**params):
    defaults = {
        "first_name": "Ivan",
        "last_name": "Khomych",
    }
    defaults.update(params)
    return Crew.objects.create(**defaults)


class UnauthenticatedCrewTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required(self):
        res = self.client.get(CREW_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedCrewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="user@example.com", password="password123"
        )
        self.client.force_authenticate(self.user)

    def test_crew_list(self):
        sample_crew()
        sample_crew(first_name="John", last_name="Doe")
        res = self.client.get(CREW_URL)
        serializer = CrewSerializer(Crew.objects.all(), many=True)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, res.data["results"])

    def test_crew_detail(self):
        crew = sample_crew()
        url = f"{CREW_URL}{crew.id}/"
        res = self.client.get(url)
        serializer = CrewSerializer(crew)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, res.data)

    def test_create_crew_forbidden(self):
        data = {"first_name": "Test Crew", "last_name": "Testovich"}
        res = self.client.post(CREW_URL, data)

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AdminCrewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="admin@example.com", password="adminpassword", is_staff=True
        )
        self.client.force_authenticate(self.user)

    def test_create_crew_allowed_for_admin(self):
        data = {"first_name": "Test Crew", "last_name": "Testovich"}
        res = self.client.post(CREW_URL, data)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
