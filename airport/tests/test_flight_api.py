from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.db.models import ExpressionWrapper, IntegerField, F, Count
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.test import TestCase

from airport.models import Route, Airplane, Crew, Flight, Airport
from airport.serializers import FlightListSerializer, FlightRetrieveSerializer
from airport.tests.test_airplane_api import sample_airplane
from airport.tests.test_crew_api import sample_crew
from airport.tests.test_route_api import sample_route

FLIGHT_URL = reverse("airport:flight-list")


def sample_flight(
        route: Route = None,
        airplane: Airplane = None,
        crew: list[Crew] = None,
        **params
) -> Flight:
    if route is None:
        route = sample_route()
    if airplane is None:
        airplane = Airplane.objects.filter(id=1).first()
        if airplane is None:
            airplane = sample_airplane()
    if crew is None:
        ls_crew = []
        ls_crew.append(sample_crew())
        ls_crew.append(sample_crew(first_name="John", last_name="Doe"))
        crew = ls_crew

    defaults = {
        "departure_time": datetime(2021, 1, 1, 12, 0, tzinfo=timezone.utc),
        "arrival_time": datetime(2021, 1, 1, 14, 0, tzinfo=timezone.utc),
    }
    defaults.update(params)
    flight = Flight.objects.create(route=route, airplane=airplane, **defaults)
    flight.crew.add(*crew)
    return flight


class UnauthenticatedFlightTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        sample_flight(
            departure_time=datetime(2021, 1, 1, 12, 0, tzinfo=timezone.utc),
        )
        sample_flight(
            departure_time=datetime(2021, 1, 2, 12, 0, tzinfo=timezone.utc),
        )

    def test_auth_required(self):
        response = self.client.get(FLIGHT_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthorizedFlightTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="test@example.com", password="testpass"
        )

        self.client.force_authenticate(self.user)

    @staticmethod
    def get_queryset():
        queryset = (
            Flight.objects.select_related("route", "airplane")
            .prefetch_related("crew")
            .annotate(
                tickets_available=ExpressionWrapper(
                    F("airplane__rows") * F("airplane__seats_in_row"),
                    output_field=IntegerField(),
                )
                - Count("tickets", distinct=True)
            )
        )
        return queryset

    def test_flight_list(self):
        response = self.client.get(FLIGHT_URL)
        serializer = FlightListSerializer(self.get_queryset(), many=True)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"], serializer.data)

    def test_flight_list_filtering_by_departure_date(self):
        response = self.client.get(
            FLIGHT_URL,
            {"departure_date": "2021-01-01"}
        )
        queryset = self.get_queryset().filter(
            departure_time__date="2021-01-01"
        )
        serializer = FlightListSerializer(queryset, many=True)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"], serializer.data)

    def test_flight_list_filtering_by_route(self):
        route = sample_route(
            source=Airport.objects.filter(id=1).first(),
            destination=Airport.objects.create(name="Another Airport"),
        )
        sample_flight(route=route)
        response = self.client.get(FLIGHT_URL, {"route": route.route_str})
        queryset = self.get_queryset().filter(
            route_str__icontains=route.route_str
        )
        serializer = FlightListSerializer(queryset, many=True)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"], serializer.data)

    def test_flight_retrieve(self):
        self.flight = sample_flight(
            departure_time=datetime(2021, 1, 5, 12, 0, tzinfo=timezone.utc),
        )
        url = reverse("airport:flight-detail", args=[self.flight.id])
        response = self.client.get(url)
        serializer = FlightRetrieveSerializer(self.flight)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, serializer.data)

    def test_flight_create_forbidden(self):
        data = {
            "route": 1,
            "airplane": 1,
            "departure_time": datetime(2021, 1, 1, 12, 0, tzinfo=timezone.utc),
            "arrival_time": datetime(2021, 1, 1, 14, 0, tzinfo=timezone.utc),
        }
        res = self.client.post(FLIGHT_URL, data)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AdminFlightTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="admin@example.com",
            password="password123",
            is_staff=True,
        )
        self.client.force_authenticate(self.user)

    def test_create_flight_allowed_for_admin(self):
        route = sample_route()
        airplane = sample_airplane()
        data = {
            "route": route.id,
            "airplane": airplane.id,
            "departure_time": datetime(
                2021, 1, 1, 12, 0, tzinfo=timezone.utc
            ).isoformat(),
            "arrival_time": datetime(
                2021, 1, 1, 14, 0, tzinfo=timezone.utc
            ).isoformat(),
        }
        print(data)
        res = self.client.post(FLIGHT_URL, data=data)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_flight_validate_arrival_time(self):
        route = sample_route()
        airplane = sample_airplane()
        data = {
            "route": route.id,
            "airplane": airplane.id,
            "departure_time": datetime(
                2021, 1, 1, 14, 0, tzinfo=timezone.utc
            ).isoformat(),
            "arrival_time": datetime(
                2021, 1, 1, 12, 0, tzinfo=timezone.utc
            ).isoformat(),
        }
        print(data)
        res = self.client.post(FLIGHT_URL, data=data)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
