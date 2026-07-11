from django.urls import path

from . import views

urlpatterns = [
    path("auth/register/", views.register),
    path("auth/login/", views.login),
    path("auth/token/refresh/", views.token_refresh),
    path("services/", views.services),
    path("admin/services/", views.admin_services),
    path("admin/services/<int:service_id>/", views.update_service),
    path("admin/slots/", views.admin_slots),
    path("services/<int:service_id>/available-slots/", views.available_slots),
    path("bookings/", views.bookings),
    path("bookings/my/", views.my_bookings),
    path("bookings/<int:booking_id>/", views.booking_detail),
    path("bookings/<int:booking_id>/cancel/", views.cancel_booking),
    path("admin/bookings/", views.admin_bookings),
    path("admin/queue/", views.daily_queue),
    path("admin/dashboard/", views.dashboard),
]
