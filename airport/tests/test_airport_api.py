from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from airport.models import Airport
from airport.serializers import AirportSerializer

AIRPORT_URL = "/api/airport/airports/"


def sample_airport(**params):
    defaults = {
        "name": "Test Airport",  # is unique
        "closest_big_city": "Test City",
    }
    defaults.update(params)

    return Airport.objects.create(**defaults)


class UnauthorizedAirportTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_unauthorized_access(self):
        response = self.client.get(AIRPORT_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthorizedAirportTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="test@example.com", password="testpassword"
        )
        self.client.force_authenticate(user=self.user)

    def test_airports_list(self):
        sample_airport()
        sample_airport(name="Another Airport")
        response = self.client.get(AIRPORT_URL)
        serializer = AirportSerializer(Airport.objects.all(), many=True)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, response.data["results"])

    def test_airports_filtered_by_closest_big_city(self):
        sample_airport(closest_big_city="Test City")
        sample_airport(name="Another Airport", closest_big_city="Another City")
        response = self.client.get(
            AIRPORT_URL,
            {"closest_big_city": "Test City"}
        )
        serializer = AirportSerializer(
            Airport.objects.filter(closest_big_city="Test City"), many=True
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, response.data["results"])

    def test_airports_retrieve(self):
        airport = sample_airport()
        response = self.client.get(AIRPORT_URL + f"{airport.id}/")
        serializer = AirportSerializer(airport)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, response.data)

    def test_airports_create_forbidden(self):
        data = {
            "name": "Test Airport",
            "closest_big_city": "Test City",
        }
        response = self.client.post(AIRPORT_URL, data=data)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class AdminAirportTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="admin@example.com",
            password="password123",
            is_staff=True,
        )
        self.client.force_authenticate(self.user)

    def test_create_airport_is_allowed(self):
        data = {
            "name": "Test Airport",
            "closest_big_city": "Test City",
        }
        response = self.client.post(AIRPORT_URL, data=data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
