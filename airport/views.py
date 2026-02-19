from django.db.models import F, Count, ExpressionWrapper, IntegerField
from django.db.models.aggregates import Sum
from rest_framework import viewsets

from airport.models import (
    Flight,
    Route,
    Airport,
    Airplane,
    AirplaneType,
    Crew,
    Order,
    Ticket,
)
from airport.serializers import (
    FlightSerializer,
    RouteSerializer,
    AirportSerializer,
    AirplaneSerializer,
    CrewSerializer,
    OrderSerializer,
    AirplaneTypeSerializer,
    AirplaneListSerializer,
    RouteListSerializer,
    FlightRetrieveSerializer,
    FlightListSerializer,
)


class FlightViewSet(viewsets.ModelViewSet):
    queryset = Flight.objects.all()

    def get_serializer_class(self):
        if self.action == "list":
            return FlightListSerializer
        elif self.action == "retrieve":
            return FlightRetrieveSerializer
        return FlightSerializer

    def get_queryset(self):
        queryset = self.queryset.select_related("route", "airplane").prefetch_related(
            "crew"
        )

        if self.action == "retrieve":
            queryset = queryset.prefetch_related("tickets")

        if self.action in ["list", "retrieve"]:
            queryset = queryset.annotate(
                tickets_available=ExpressionWrapper(
                    F("airplane__rows") * F("airplane__seats_in_row"),
                    output_field=IntegerField(),
                )
                - Count("tickets", distinct=True)
            )

        return queryset


class AirportViewSet(viewsets.ModelViewSet):
    queryset = Airport.objects.all()
    serializer_class = AirportSerializer


class AirplaneViewSet(viewsets.ModelViewSet):
    queryset = Airplane.objects.select_related("airplane_type")

    def get_serializer_class(self):
        if self.action in ["list", "retrieve"]:
            return AirplaneListSerializer
        return AirplaneSerializer


class AirplaneTypeViewSet(viewsets.ModelViewSet):
    queryset = AirplaneType.objects.all()
    serializer_class = AirplaneTypeSerializer


class CrewViewSet(viewsets.ModelViewSet):
    queryset = Crew.objects.all()
    serializer_class = CrewSerializer


class RouteViewSet(viewsets.ModelViewSet):
    queryset = Route.objects.select_related("source", "destination")

    def get_serializer_class(self):
        if self.action in ["list", "retrieve"]:
            return RouteListSerializer

        return RouteSerializer


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
