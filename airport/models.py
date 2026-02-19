from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Flight(models.Model):
    route = models.ForeignKey("Route", on_delete=models.CASCADE, related_name="flights")
    route_str = models.CharField(
        max_length=255,
        editable=False,
        default="",
        help_text="The route as a string for display purposes",
    )
    airplane = models.ForeignKey(
        "Airplane", on_delete=models.CASCADE, related_name="flights"
    )
    crew = models.ManyToManyField("Crew", related_name="flights")
    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField()

    class Meta:
        ordering = ["departure_time"]

    def clean(self):
        super().clean()
        if self.departure_time and self.arrival_time:
            if self.arrival_time <= self.departure_time:
                raise ValidationError(
                    {"arrival_time": "Arrival time must be after departure time"}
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


class Airplane(models.Model):
    name = models.CharField(max_length=255, unique=True)
    rows = models.IntegerField()
    seats_in_row = models.IntegerField()
    airplane_type = models.ForeignKey(
        "AirplaneType",
        on_delete=models.CASCADE,
        related_name="airplanes",
    )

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
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders"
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
    order = models.ForeignKey("Order", on_delete=models.CASCADE, related_name="tickets")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["row", "seat", "flight"], name="unique_ticket_for_flight"
            ),
        ]
        ordering = ["order", "flight", "row", "seat"]

    def __str__(self):
        return (
            f"Ticket {self.id} for row {self.row} seat "
            f"{self.seat} on flight {self.flight}"
        )
