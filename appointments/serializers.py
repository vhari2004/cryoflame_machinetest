from django.contrib.auth.models import User
from rest_framework import serializers

from .models import AppointmentSlot, Booking, Service


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["username", "password", "first_name", "last_name", "email"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["id", "name", "description", "duration_minutes", "is_active", "created_at", "updated_at"]


class SlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = AppointmentSlot
        fields = ["id", "service", "date", "start_time", "end_time", "capacity", "is_active", "created_at"]

    def validate(self, attrs):
        if attrs.get("end_time") <= attrs.get("start_time"):
            raise serializers.ValidationError("End time must be after start time.")
        return attrs


class BookingSerializer(serializers.ModelSerializer):
    service = serializers.CharField(source="service.name", read_only=True)
    date = serializers.DateField(source="slot.date", read_only=True)
    time = serializers.TimeField(source="slot.start_time", read_only=True)

    class Meta:
        model = Booking
        fields = ["id", "booking_reference", "service", "date", "time", "queue_number", "status", "booked_at", "cancelled_at"]


class AdminBookingSerializer(BookingSerializer):
    customer = serializers.CharField(source="customer.username", read_only=True)

    class Meta(BookingSerializer.Meta):
        fields = ["id", "booking_reference", "customer", "service", "date", "time", "queue_number", "status", "booked_at", "cancelled_at"]
