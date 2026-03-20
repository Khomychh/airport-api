import os
import uuid
from datetime import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Flight(models.Model):
    route = models.ForeignKey(
        "Route",
        on_delete=models.CASCADE,
        related_name="flights"
    )
    route_str = models.CharField(
        max_length=255,
        editable=False,
        default="",
        help_text="The route as a string for display purposes",
    )
    airplane = models.ForeignKey(
        "Airplane", on_delete=models.CASCADE, related_name="flights"
    )
    crew = models.ManyToManyField("Crew", related_name="flights", blank=True)
    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField()

    class Meta:
        ordering = ["departure_time"]

    @staticmethod
    def validate_arrival_time(
            departure_time: datetime,
            arrival_time, error_to_raise
    ):
        if not departure_time:
            raise error_to_raise(
                {"departure_time": "Departure time is required"}
            )
        if not arrival_time:
            raise error_to_raise({"arrival_time": "Arrival time is required"})

        if departure_time and arrival_time:
            if arrival_time <= departure_time:
                raise error_to_raise(
                    {"arrival_time": "Arrival time must be "
                                     "after departure time"}
                )

    def clean(self):
        super().clean()
        self.validate_arrival_time(
            departure_time=self.departure_time,
            arrival_time=self.arrival_time,
            error_to_raise=ValidationError,
        )

    def save(self, *args, **kwargs):
        if self.route_id:
            self.route_str = f"{self.route.source} -> {self.route.destination}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.route_str} departing at {self.departure_time}"


class Airport(models.Model):
    name = models.CharField(max_length=255, unique=True)
    closest_big_city = models.CharField(max_length=255)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


def airplane_image_file_path(instance, filename):
    _, extension = os.path.splitext(filename)
    filename = f"{slugify(instance.name)}-{uuid.uuid4()}{extension}"

    return os.path.join("uploads/airplanes/", filename)


class Airplane(models.Model):
    name = models.CharField(max_length=255, unique=True)
    rows = models.PositiveSmallIntegerField()
    seats_in_row = models.PositiveSmallIntegerField()
    airplane_type = models.ForeignKey(
        "AirplaneType",
        on_delete=models.CASCADE,
        related_name="airplanes",
    )
    image = models.ImageField(null=True, upload_to=airplane_image_file_path)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class AirplaneType(models.Model):
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        verbose_name = "airplane type"
        verbose_name_plural = "airplane types"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Crew(models.Model):
    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)

    class Meta:
        ordering = ["first_name", "last_name"]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Route(models.Model):
    source = models.ForeignKey(
        "Airport", on_delete=models.CASCADE, related_name="routes_from"
    )
    destination = models.ForeignKey(
        "Airport", on_delete=models.CASCADE, related_name="routes_to"
    )
    distance = models.IntegerField()
    route_str = models.CharField(max_length=510, editable=False, default="")

    def __str__(self):
        return self.route_str

    def save(self, *args, **kwargs):
        self.route_str = f"{self.source} -> {self.destination}"
        super().save(*args, **kwargs)


class Order(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders"
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order {self.id} created at {self.created_at} by {self.user}"


class Ticket(models.Model):
    row = models.IntegerField()
    seat = models.IntegerField()
    flight = models.ForeignKey(
        "Flight", on_delete=models.CASCADE, related_name="tickets"
    )
    order = models.ForeignKey(
        "Order",
        on_delete=models.CASCADE,
        related_name="tickets"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["row", "seat", "flight"],
                name="unique_ticket_for_flight"
            ),
        ]
        ordering = ["order", "flight", "row", "seat"]

    @staticmethod
    def validate_seat(seat: int, row: int, flight: Flight, error_to_raise):
        if row < 1 or row > flight.airplane.rows:
            raise error_to_raise(
                {"row": "Row number is out of bounds for the airplane."}
            )
        if seat < 1 or seat > flight.airplane.seats_in_row:
            raise error_to_raise(
                {"seat": "Seat number is out of bounds for the airplane."}
            )

    @staticmethod
    def validate_is_departed(flight: Flight, error_to_raise):
        if flight and flight.departure_time < timezone.now():
            raise error_to_raise({"flight": "Flight has already departed"})

    def clean(self):
        super().clean()
        self.validate_seat(
            row=self.row,
            seat=self.seat,
            flight=self.flight,
            error_to_raise=ValidationError,
        )
        self.validate_departure_time(
            flight=self.flight,
            error_to_raise=ValidationError
        )

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"Ticket {self.id} for row {self.row} seat "
            f"{self.seat} on flight {self.flight}"
        )
