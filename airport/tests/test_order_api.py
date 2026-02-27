from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.test import TestCase

from airport.models import Order
from airport.serializers import OrderSerializer
from airport.tests.test_airplane_api import sample_airplane
from airport.tests.test_flight_api import sample_flight

ORDER_URL = reverse("airport:order-list")


def sample_order(user):
    return Order.objects.create(user=user)


class UnauthenticatedOrderTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required(self):
        response = self.client.get(ORDER_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedOrderTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="test@example.com", password="testpass"
        )
        self.client.force_authenticate(self.user)

    def test_order_list_only_users(self):
        an_user = get_user_model().objects.create_user(
            email="an_test@example.com", password="testpass"
        )
        sample_order(user=self.user)
        sample_order(user=an_user)

        response = self.client.get(ORDER_URL)
        serializer = OrderSerializer(
            Order.objects.filter(user=self.user),
            many=True
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["results"], serializer.data)

    def test_order_create(self):
        airplane = sample_airplane(
            rows=10,
            seats_in_row=6,
        )
        flight = sample_flight(
            airplane=airplane,
            departure_time=datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc),
            arrival_time=datetime(2027, 1, 1, 14, 0, tzinfo=timezone.utc),
        )
        data = {
            "tickets": [
                {
                    "flight": flight.id,
                    "row": 1,
                    "seat": 1,
                },
                {
                    "flight": flight.id,
                    "row": 1,
                    "seat": 2,
                },
            ]
        }

        response = self.client.post(ORDER_URL, data=data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_order_delete_not_allowed(self):
        order = sample_order(user=self.user)
        url = reverse("airport:order-detail", args=[order.id])
        response = self.client.delete(url)
        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED
        )

    def test_order_ticket_validate_date(self):
        """
        Test that ticket validation fails if date is in the past
        """
        flight = sample_flight(
            departure_time=datetime(2021, 1, 1, 12, 0, tzinfo=timezone.utc),
            arrival_time=datetime(2021, 1, 1, 14, 0, tzinfo=timezone.utc),
        )
        data = {
            "tickets": [
                {
                    "flight": flight.id,
                    "row": 1,
                    "seat": 1,
                },
            ]
        }

        response = self.client.post(ORDER_URL, data=data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_order_ticket_validate_seat(self):
        """
        Test that ticket validation fails if seat is not available
        """
        airplane = sample_airplane(
            rows=10,
            seats_in_row=6,
        )
        flight = sample_flight(
            airplane=airplane,
        )
        data_with_wrong_row = {
            "tickets": [
                {
                    "flight": flight.id,
                    "row": 11,
                    "seat": 2,
                }
            ]
        }

        response = self.client.post(
            ORDER_URL,
            data=data_with_wrong_row,
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        data_with_wrong_seat = {
            "tickets": [
                {
                    "flight": flight.id,
                    "row": 1,
                    "seat": 11,
                }
            ]
        }
        response = self.client.post(
            ORDER_URL,
            data=data_with_wrong_seat,
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
