from django.db.models import F, Count, ExpressionWrapper, IntegerField, Value
from django.db.models.functions import Concat
from django.utils.dateparse import parse_date
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from airport.models import (
    Flight,
    Route,
    Airport,
    Airplane,
    AirplaneType,
    Crew,
    Order,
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
    AirplaneImageSerializer,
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
        queryset = (
            self.queryset
            .select_related("route", "airplane")
            .prefetch_related("crew")
        )

        route = self.request.query_params.get("route", None)
        is_tickets_available = self.request.query_params.get(
            "is_tickets_available", None
        )
        departure_date = self.request.query_params.get("departure_date", None)

        if route:
            queryset = queryset.filter(route_str__icontains=route)

        if is_tickets_available:
            queryset = queryset.filter(tickets_available__gt=0)

        if departure_date:
            d = parse_date(departure_date)
            if d:
                queryset = queryset.filter(departure_time__date=d)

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

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "route",
                type=OpenApiTypes.STR,
                description="Filter by route",
                required=False,
            ),
            OpenApiParameter(
                "is_tickets_available",
                type=OpenApiTypes.BOOL,
                description="Filter by tickets availability",
                required=False,
            ),
            OpenApiParameter(
                "departure_date",
                type=OpenApiTypes.DATE,
                description="Filter by departure date in format YYYY-MM-DD",
                required=False,
            ),
        ]
    )
    def list(self, request, *args, **kwargs):
        """
        Retrieve flights with optional routes,
        is_tickets_available, departure_date filtering.
        """
        return super().list(request, *args, **kwargs)


class AirportViewSet(viewsets.ModelViewSet):
    queryset = Airport.objects.all()
    serializer_class = AirportSerializer

    def get_queryset(self):
        closest_big_city = self.request.query_params.get(
            "closest_big_city",
            None
        )
        if closest_big_city:
            self.queryset = self.queryset.filter(
                closest_big_city__icontains=closest_big_city
            ).order_by("closest_big_city")
        return self.queryset

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "closest_big_city",
                type=OpenApiTypes.STR,
                description="Filter by closest big city",
                required=False,
            )
        ]
    )
    def list(self, request, *args, **kwargs):
        """
        List airports with optional closest big city filtering.
        """
        return super().list(request, *args, **kwargs)


class AirplaneViewSet(viewsets.ModelViewSet):
    queryset = Airplane.objects.select_related("airplane_type")

    def get_serializer_class(self):
        if self.action in ["list", "retrieve"]:
            return AirplaneListSerializer

        if self.action == "upload_image":
            return AirplaneImageSerializer

        return AirplaneSerializer

    def get_queryset(self):
        name = self.request.query_params.get("name", None)
        if name:
            self.queryset = self.queryset.filter(
                name__icontains=name
            ).order_by("name")
        return self.queryset

    @extend_schema(
        description="Upload image to airplane.",
        request=AirplaneImageSerializer,
        responses={status.HTTP_200_OK: AirplaneSerializer},
    )
    @action(
        methods=["POST"],
        detail=True,
        url_path="upload-image",
        permission_classes=[IsAdminUser],
    )
    def upload_image(self, request, pk=None):
        """Endpoint for uploading image to airplane."""
        airplane = self.get_object()
        serializer = self.get_serializer(airplane, data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "name",
                type=OpenApiTypes.STR,
                description="Filter by name",
                required=False,
            )
        ]
    )
    def list(self, request, *args, **kwargs):
        """
        List airplanes with optional name filtering.
        """
        return super().list(request, *args, **kwargs)


class AirplaneTypeViewSet(viewsets.ModelViewSet):
    queryset = AirplaneType.objects.all()
    serializer_class = AirplaneTypeSerializer


class CrewViewSet(viewsets.ModelViewSet):
    queryset = Crew.objects.all()
    serializer_class = CrewSerializer

    def get_queryset(self):
        queryset = self.queryset
        full_name = self.request.query_params.get("full_name", None)
        if self.action == "list":
            if full_name:
                queryset = (
                    queryset.annotate(
                        full_name=Concat("first_name", Value(" "), "last_name")
                    )
                    .filter(full_name__icontains=full_name)
                    .order_by("full_name")
                )
        return queryset

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "full_name",
                type=OpenApiTypes.STR,
                description="Filter by full name",
                required=False,
            )
        ]
    )
    def list(self, request, *args, **kwargs):
        """
        List crew members with optional full name filtering.
        """
        return super().list(request, *args, **kwargs)


class RouteViewSet(viewsets.ModelViewSet):
    queryset = Route.objects.select_related("source", "destination")

    def get_serializer_class(self):
        if self.action in ["list", "retrieve"]:
            return RouteListSerializer

        return RouteSerializer

    def get_queryset(self):
        queryset = self.queryset
        source = self.request.query_params.get("source", None)
        destination = self.request.query_params.get("destination", None)

        if source:
            queryset = queryset.filter(
                source__name__icontains=source
            ).order_by("source")
        if destination:
            queryset = queryset.filter(
                destination__name__icontains=destination
            ).order_by("destination")

        return queryset

    @extend_schema(
        parameters=[
            OpenApiParameter(
                "source",
                type=OpenApiTypes.STR,
                description="Filter by source airport",
                required=False,
            ),
            OpenApiParameter(
                "destination",
                type=OpenApiTypes.STR,
                description="Filter by destination airport",
                required=False,
            ),
        ]
    )
    def list(self, request, *args, **kwargs):
        """
        List routes with optional source and destination filtering.
        """
        return super().list(request, *args, **kwargs)


class OrderViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    GenericViewSet,
):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
