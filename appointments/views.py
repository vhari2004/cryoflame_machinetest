from django.contrib.auth import authenticate
from django.db.models import Count, F, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.utils import OpenApiTypes, extend_schema

from .models import AppointmentSlot, Booking, Service
from .permissions import IsAdminUser
from .serializers import AdminBookingSerializer, BookingSerializer, RegisterSerializer, ServiceSerializer, SlotSerializer
from .services import cancel_existing_booking, create_booking


def paginate(request, queryset, serializer_class):
    paginator = PageNumberPagination()
    page = paginator.paginate_queryset(queryset, request)
    return paginator.get_paginated_response(serializer_class(page, many=True).data)


@extend_schema(request=RegisterSerializer, responses=OpenApiTypes.OBJECT)
@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    refresh = RefreshToken.for_user(user)
    return Response({"user": RegisterSerializer(user).data, "refresh": str(refresh), "access": str(refresh.access_token)}, status=status.HTTP_201_CREATED)


@extend_schema(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    user = authenticate(username=request.data.get("username"), password=request.data.get("password"))
    if not user:
        return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)
    refresh = RefreshToken.for_user(user)
    return Response({"refresh": str(refresh), "access": str(refresh.access_token)})


@extend_schema(request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
@api_view(["POST"])
@permission_classes([AllowAny])
def token_refresh(request):
    serializer = TokenRefreshSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(serializer.validated_data)


@extend_schema(responses=ServiceSerializer(many=True))
@api_view(["GET"])
@permission_classes([AllowAny])
def services(request):
    return paginate(request, Service.objects.filter(is_active=True), ServiceSerializer)


@extend_schema(request=ServiceSerializer, responses=ServiceSerializer)
@api_view(["POST"])
@permission_classes([IsAdminUser])
def admin_services(request):
    serializer = ServiceSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(request=ServiceSerializer, responses=ServiceSerializer)
@api_view(["PATCH"])
@permission_classes([IsAdminUser])
def update_service(request, service_id):
    try:
        service = Service.objects.get(pk=service_id)
    except Service.DoesNotExist:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
    serializer = ServiceSerializer(service, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)


@extend_schema(request=SlotSerializer, responses=SlotSerializer)
@api_view(["POST"])
@permission_classes([IsAdminUser])
def admin_slots(request):
    serializer = SlotSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(responses=OpenApiTypes.OBJECT)
@api_view(["GET"])
@permission_classes([AllowAny])
def available_slots(request, service_id):
    now = timezone.localtime()
    slots = AppointmentSlot.objects.filter(service_id=service_id, service__is_active=True, is_active=True).filter(Q(date__gt=now.date()) | Q(date=now.date(), start_time__gt=now.time()))
    if request.query_params.get("date"):
        slots = slots.filter(date=request.query_params["date"])
    slots = slots.annotate(booked_count=Count("bookings", filter=~Q(bookings__status=Booking.Status.CANCELLED))).annotate(remaining_slots=F("capacity") - F("booked_count"))
    data = [{"slot_id": slot.id, "date": slot.date, "start_time": slot.start_time, "capacity": slot.capacity, "booked_count": slot.booked_count, "remaining_slots": slot.remaining_slots} for slot in slots]
    paginator = PageNumberPagination()
    page = paginator.paginate_queryset(data, request)
    return paginator.get_paginated_response(page)


@extend_schema(request=OpenApiTypes.OBJECT, responses=BookingSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def bookings(request):
    booking = create_booking(request.user, request.data.get("slot_id"))
    return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


@extend_schema(responses=BookingSerializer(many=True))
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def my_bookings(request):
    queryset = Booking.objects.filter(customer=request.user).select_related("service", "slot")
    return paginate(request, queryset, BookingSerializer)


@extend_schema(responses=BookingSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def booking_detail(request, booking_id):
    try:
        booking = Booking.objects.select_related("service", "slot").get(pk=booking_id)
    except Booking.DoesNotExist:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
    if not request.user.is_staff and booking.customer_id != request.user.id:
        return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
    return Response(AdminBookingSerializer(booking).data if request.user.is_staff else BookingSerializer(booking).data)


@extend_schema(request=None, responses=BookingSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def cancel_booking(request, booking_id):
    booking = cancel_existing_booking(request.user, booking_id)
    return Response(BookingSerializer(booking).data)


@extend_schema(responses=AdminBookingSerializer(many=True))
@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_bookings(request):
    return paginate(request, Booking.objects.select_related("customer", "service", "slot"), AdminBookingSerializer)


@extend_schema(responses=AdminBookingSerializer(many=True))
@api_view(["GET"])
@permission_classes([IsAdminUser])
def daily_queue(request):
    date = request.query_params.get("date", timezone.localdate())
    queryset = Booking.objects.filter(slot__date=date).select_related("customer", "service", "slot").order_by("queue_number")
    return paginate(request, queryset, AdminBookingSerializer)


@extend_schema(responses=OpenApiTypes.OBJECT)
@api_view(["GET"])
@permission_classes([IsAdminUser])
def dashboard(request):
    today = timezone.localdate()
    today_bookings = Booking.objects.filter(slot__date=today)
    totals = today_bookings.aggregate(total_bookings=Count("id"), confirmed=Count("id", filter=Q(status=Booking.Status.CONFIRMED)), completed=Count("id", filter=Q(status=Booking.Status.COMPLETED)), cancelled=Count("id", filter=Q(status=Booking.Status.CANCELLED)), no_show=Count("id", filter=Q(status=Booking.Status.NO_SHOW)))
    service = today_bookings.values("service__name").annotate(total_bookings=Count("id")).order_by("-total_bookings").first()
    slot = today_bookings.values("slot__start_time").annotate(total_bookings=Count("id")).order_by("-total_bookings").first()
    return Response({"today": totals, "most_booked_service": {"name": service["service__name"], "total_bookings": service["total_bookings"]} if service else None, "busiest_slot": {"time": slot["slot__start_time"], "total_bookings": slot["total_bookings"]} if slot else None})
