from django.db import transaction
from rest_framework import serializers

from airport.models import (
    Airport,
    Flight,
    Airplane,
    Crew,
    AirplaneType,
    Order,
    Ticket,
    Route,
)


class AirportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airport
        fields = (
            "id",
            "name",
            "closest_big_city",
        )


class AirplaneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airplane
        fields = (
            "id",
            "name",
            "rows",
            "seats_in_row",
            "airplane_type",
        )


class AirplaneListSerializer(serializers.ModelSerializer):
    airplane_type = serializers.CharField(
        source="airplane_type.name",
        read_only=True
    )

    class Meta:
        model = Airplane
        fields = (
            "id",
            "name",
            "rows",
            "seats_in_row",
            "airplane_type",
        )


class AirplaneImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airplane
        fields = ("id", "image")


class AirplaneTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AirplaneType
        fields = (
            "id",
            "name",
        )


class CrewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Crew
        fields = (
            "id",
            "first_name",
            "last_name",
        )


class RouteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Route
        fields = (
            "id",
            "source",
            "destination",
            "distance",
        )


class RouteListSerializer(serializers.ModelSerializer):
    source = serializers.CharField(source="source.name", read_only=True)
    destination = serializers.CharField(
        source="destination.name",
        read_only=True
    )

    class Meta:
        model = Route
        fields = (
            "id",
            "source",
            "destination",
            "distance",
        )


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = (
            "id",
            "row",
            "seat",
            "flight",
        )

    def validate(self, attrs):
        Ticket.validate_seat(
            row=attrs["row"],
            seat=attrs["seat"],
            flight=attrs["flight"],
            error_to_raise=serializers.ValidationError,
        )
        Ticket.validate_is_departed(
            flight=attrs["flight"], error_to_raise=serializers.ValidationError
        )
        return attrs


class TicketRetrieveForFlightSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = (
            "row",
            "seat",
        )


class OrderSerializer(serializers.ModelSerializer):
    tickets = TicketSerializer(many=True, read_only=False, allow_empty=False)

    class Meta:
        model = Order
        fields = ("id", "created_at", "tickets")

    def create(self, validated_data):
        with transaction.atomic():
            tickets_data = validated_data.pop("tickets")
            order = Order.objects.create(**validated_data)
            for ticket_data in tickets_data:
                Ticket.objects.create(order=order, **ticket_data)
            return order


class FlightSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flight
        fields = (
            "id",
            "route",
            "airplane",
            "crew",
            "departure_time",
            "arrival_time",
        )

    def validate(self, attrs):
        departure_time = attrs.get("departure_time")
        arrival_time = attrs.get("arrival_time")
        Flight.validate_arrival_time(
            departure_time=departure_time,
            arrival_time=arrival_time,
            error_to_raise=serializers.ValidationError,
        )
        return attrs


class FlightListSerializer(FlightSerializer):
    route = serializers.SlugRelatedField(
        slug_field="route_str",
        read_only=True
    )
    airplane = serializers.SlugRelatedField(slug_field="name", read_only=True)
    crew = serializers.StringRelatedField(many=True, read_only=True)
    tickets_available = serializers.IntegerField(read_only=True)

    class Meta:
        model = Flight
        fields = (
            "id",
            "route",
            "airplane",
            "crew",
            "departure_time",
            "arrival_time",
            "tickets_available",
        )


class FlightRetrieveSerializer(serializers.ModelSerializer):
    route = serializers.SlugRelatedField(
        slug_field="route_str",
        read_only=True
    )
    airplane = AirplaneListSerializer(read_only=True)
    crew = serializers.StringRelatedField(many=True, read_only=True)
    taken_seats = TicketRetrieveForFlightSerializer(
        many=True, read_only=True, source="tickets"
    )
    tickets_available = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Flight
        fields = (
            "id",
            "route",
            "airplane",
            "crew",
            "departure_time",
            "arrival_time",
            "tickets_available",
            "taken_seats",
        )

    def get_tickets_available(self, obj: Flight) -> int:
        total_seats = obj.airplane.rows * obj.airplane.seats_in_row
        taken = obj.tickets.count()
        return total_seats - taken
