from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.test import TestCase

from airport.models import Airport, Route
from airport.serializers import RouteListSerializer

ROUTES_URL = "/api/airport/routes/"


def sample_route(
        source: Airport = None,
        destination: Airport = None,
        **params
):
    if not source:
        source, _ = Airport.objects.get_or_create(
            name="Test Airport 1", closest_big_city="Test City 1"
        )
    if not destination:
        destination, _ = Airport.objects.get_or_create(
            name="Test Airport 2", closest_big_city="Test City 2"
        )
    defaults = {
        "distance": 100,
    }
    defaults.update(params)
    return Route.objects.create(
        source=source,
        destination=destination,
        **defaults
    )


class UnauthenticatedRouteTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required(self):
        response = self.client.get(ROUTES_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedRouteTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="user@example.com", password="testpassword"
        )
        self.client.force_authenticate(self.user)

    def test_routes_list(self):
        sample_route()
        sample_route(distance=200)

        res = self.client.get(ROUTES_URL)
        serializer = RouteListSerializer(Route.objects.all(), many=True)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["results"], serializer.data)

    def test_routes_filtered_by_source(self):
        sample_route(source=Airport.objects.create(name="Test Airport 1"))
        sample_route(source=Airport.objects.create(name="Another Airport"))

        res = self.client.get(ROUTES_URL, {"source": "Test Airport 1"})
        serializer = RouteListSerializer(
            Route.objects.filter(source__name="Test Airport 1"), many=True
        )

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["results"], serializer.data)

    def test_routes_retrieve(self):
        route = sample_route()
        url = reverse("airport:route-detail", args=[route.id])
        res = self.client.get(url)
        serializer = RouteListSerializer(route)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, serializer.data)

    def test_create_route_forbidden(self):
        data = {"source": 1, "destination": 2, "distance": 100}
        res = self.client.post(ROUTES_URL, data)

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AdminRouteTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="admin@example.com", password="testpassword", is_staff=True
        )
        self.client.force_authenticate(self.user)

    def test_create_route_allowed(self):
        source = Airport.objects.create(name="Test Airport 1")
        destination = Airport.objects.create(name="Test Airport 2")
        data = {
            "source": source.id,
            "destination": destination.id,
            "distance": 100
        }
        res = self.client.post(ROUTES_URL, data)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
