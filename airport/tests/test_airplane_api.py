import os
import tempfile

from PIL import Image
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.test import TestCase

from airport.models import AirplaneType, Airplane
from airport.serializers import AirplaneListSerializer

AIRPLANE_URL = "/api/airport/airplanes/"


def sample_airplane_type(**params):
    defaults = {
        "name": "Test Airplane Type",
    }
    defaults.update(params)
    return AirplaneType.objects.create(**defaults)


def sample_airplane(airplane_type: AirplaneType = None, **params):
    """Create and return a sample airplane"""
    if not airplane_type:
        airplane_type, _ = AirplaneType.objects.get_or_create(
            name="Test Airplane Type"
        )
    defaults = {
        "name": "Test Airplane",
        "rows": 10,
        "seats_in_row": 6,
    }
    defaults.update(params)

    return Airplane.objects.create(airplane_type=airplane_type, **defaults)


def image_upload_url(airplane_id: int):
    return reverse("airport:airplane-upload-image", args=[airplane_id])


def detail_url(airplane_id: int):
    return reverse("airport:airplane-detail", args=[airplane_id])


class UnauthenticatedAirplaneTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required(self):
        response = self.client.get(AIRPLANE_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthorizedAirplaneTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="test@example.com",
            password="testpassword",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_airplane_list(self):
        sample_airplane()
        sample_airplane(name="Another Airplane")

        response = self.client.get(AIRPLANE_URL)
        serializer = AirplaneListSerializer(Airplane.objects.all(), many=True)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, response.data["results"])

    def test_airplane_list_filtered_by_name(self):
        sample_airplane(name="Test Airplane")
        sample_airplane(name="Another Airplane")
        response = self.client.get(AIRPLANE_URL, {"name": "Test Airplane"})
        serializer = AirplaneListSerializer(
            Airplane.objects.filter(name="Test Airplane"), many=True
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, response.data["results"])

    def test_airplane_retrieve(self):
        airplane = sample_airplane()
        url = detail_url(airplane.id)
        res = self.client.get(url)
        serializer = AirplaneListSerializer(airplane)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(serializer.data, res.data)

    def test_create_airplane_forbidden(self):
        airplane_type = sample_airplane_type()
        data = {
            "name": "Test Airplane",
            "rows": 10,
            "seats_in_row": 6,
            "airplane_type": airplane_type.id,
        }
        res = self.client.post(AIRPLANE_URL, data)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AdminAirplaneTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="admin@example.com", password="password123", is_staff=True
        )
        self.client.force_authenticate(self.user)

    def test_create_airplane_allowed_for_admin(self):
        airplane_type = sample_airplane_type()
        data = {
            "name": "Test Airplane",
            "rows": 10,
            "seats_in_row": 6,
            "airplane_type": airplane_type.id,
        }
        res = self.client.post(AIRPLANE_URL, data)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)


class AirplaneImageUploadTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_superuser(
            email="admin@example.com",
            password="password123",
        )
        self.client.force_authenticate(self.user)
        self.airplane = sample_airplane()

    def tearDown(self):
        self.airplane.image.delete()

    def test_upload_image_for_airplane(self):
        url = image_upload_url(self.airplane.id)
        with tempfile.NamedTemporaryFile(suffix=".jpg") as ntf:
            img = Image.new("RGB", (10, 10))
            img.save(ntf, format="JPEG")
            ntf.seek(0)
            res = self.client.post(url, {"image": ntf}, format="multipart")
        self.airplane.refresh_from_db()

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("image", res.data)
        self.assertTrue(os.path.exists(self.airplane.image.path))

    def test_upload_image_bad_request(self):
        url = image_upload_url(self.airplane.id)
        res = self.client.post(url, {"image": "not image"}, format="multipart")

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
