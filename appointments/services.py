from django.db import IntegrityError, transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from .models import AppointmentSlot, Booking


def create_booking(customer, slot_id):
    if not slot_id:
        raise ValidationError({"slot_id": "This field is required."})
    with transaction.atomic():
        try:
            slot = AppointmentSlot.objects.select_for_update().select_related("service").get(pk=slot_id)
        except AppointmentSlot.DoesNotExist:
            raise ValidationError({"slot_id": "Slot not found."})
        now = timezone.localtime()
        if not slot.is_active or not slot.service.is_active:
            raise ValidationError({"slot_id": "This slot is unavailable."})
        if (slot.date, slot.start_time) <= (now.date(), now.time()):
            raise ValidationError({"slot_id": "Cannot book an expired slot."})
        if Booking.objects.filter(customer=customer, slot=slot).exclude(status=Booking.Status.CANCELLED).exists():
            raise ValidationError({"slot_id": "You have already booked this slot."})
        active_bookings = Booking.objects.filter(slot=slot).exclude(status=Booking.Status.CANCELLED)
        if active_bookings.count() >= slot.capacity:
            raise ValidationError({"slot_id": "This slot is full."})
        queue_number = (active_bookings.aggregate(last=Max("queue_number"))["last"] or 0) + 1
        try:
            return Booking.objects.create(customer=customer, service=slot.service, slot=slot, queue_number=queue_number)
        except IntegrityError:
            raise ValidationError({"slot_id": "You have already booked this slot."})


def cancel_existing_booking(user, booking_id):
    with transaction.atomic():
        try:
            booking = Booking.objects.select_for_update().select_related("service", "slot").get(pk=booking_id)
        except Booking.DoesNotExist:
            raise NotFound("Booking not found.")
        AppointmentSlot.objects.select_for_update().get(pk=booking.slot_id)
        if not user.is_staff and booking.customer_id != user.id:
            raise PermissionDenied("You cannot cancel another customer's booking.")
        if booking.status == Booking.Status.COMPLETED:
            raise ValidationError({"detail": "Completed appointments cannot be cancelled."})
        if booking.status == Booking.Status.CANCELLED:
            raise ValidationError({"detail": "Booking is already cancelled."})
        booking.status = Booking.Status.CANCELLED
        booking.cancelled_at = timezone.now()
        booking.save(update_fields=["status", "cancelled_at"])
        return booking
