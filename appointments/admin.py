from django.contrib import admin

from .models import AppointmentSlot, Booking, Service

admin.site.register(Service)
admin.site.register(AppointmentSlot)
admin.site.register(Booking)
