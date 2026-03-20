from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from airport.models import AirplaneType
from airport.serializers import AirplaneTypeSerializer

AIRPLANE_TYPE_URL = "/api/airport/airplane_types/"


def sample_airplane_type(**params):
    defaults = {
        "name": "Test Airplane Type",
    }
    defaults.update(params)

    return AirplaneType.objects.create(**defaults)


class UnauthenticatedAirportTypeTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required(self):
        res = self.client.get(AIRPLANE_TYPE_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthorizedAirplaneTypeTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="test@example.com",
            password="testpassword",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_list_airplane_types(self):
        sample_airplane_type()
        sample_airplane_type(name="Another Airport Type")

        res = self.client.get(AIRPLANE_TYPE_URL)
        serializer = AirplaneTypeSerializer(
            AirplaneType.objects.all(),
            many=True
        )

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, res.data["results"])

    def test_airplane_types_retrieve(self):
        airplane_type = sample_airplane_type()
        url = AIRPLANE_TYPE_URL + f"{airplane_type.id}/"
        res = self.client.get(url)
        serializer = AirplaneTypeSerializer(airplane_type)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, res.data)

    def test_create_airplane_type_forbidden(self):
        data = {"name": "Test Airport Type"}
        res = self.client.post(AIRPLANE_TYPE_URL, data)

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AdminAirplaneTypeTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="admin@example.com",
            password="testpassword",
            is_staff=True,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_create_airplane_type_allowed_for_admin(self):
        data = {"name": "Test Airport Type"}
        res = self.client.post(AIRPLANE_TYPE_URL, data)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
