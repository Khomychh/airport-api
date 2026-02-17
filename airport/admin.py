from django.contrib import admin

from airport.models import (
    Flight,
    Airport,
    Order,
    Route,
    Crew,
    AirplaneType,
    Airplane,
    Ticket,
)

admin.site.register(Flight)
admin.site.register(Airport)
admin.site.register(Airplane)
admin.site.register(AirplaneType)
admin.site.register(Crew)
admin.site.register(Route)
admin.site.register(Order)
admin.site.register(Ticket)
