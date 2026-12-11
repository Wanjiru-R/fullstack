
from datetime import date

from django.contrib.auth import authenticate
from django.db.models import Q
from rest_framework import generics, permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Booking, OccupiedDate, Room, User
from .serializers import BookingSerializer, OccupiedDateSerializer, RoomSerializer, UserSerializer
from .permissions import IsAdminOrReadOnly


class RoomList(generics.ListAPIView):
    queryset = Room.objects.prefetch_related("images").all().order_by("id")
    serializer_class = RoomSerializer
    permission_classes = [permissions.AllowAny]


class RoomDetail(generics.RetrieveAPIView):
    queryset = Room.objects.prefetch_related("images").all()
    serializer_class = RoomSerializer
    permission_classes = [permissions.AllowAny]


class OccupiedDatesList(generics.ListAPIView):
    serializer_class = OccupiedDateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return OccupiedDate.objects.filter(user=self.request.user).select_related("room")


class BookingList(generics.ListCreateAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Booking.objects.select_related("room", "user").order_by("-created_at")
        if self.request.user.is_staff or self.request.user.is_superuser:
            return queryset
        return queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        room = serializer.validated_data["room"]
        check_in = serializer.validated_data["check_in"]
        check_out = serializer.validated_data["check_out"]

        if check_in < date.today():
            raise ValidationError({"check_in": "Check-in cannot be in the past."})
        if check_out <= check_in:
            raise ValidationError({"check_out": "Check-out must be after check-in."})

        conflicts = Booking.objects.filter(
            room=room,
            check_in__lt=check_out,
            check_out__gt=check_in,
        ).exclude(payment_status=Booking.PaymentStatus.FAILED)
        if conflicts.exists():
            raise ValidationError({"availability": "This property is already booked for some of those dates."})

        nights = (check_out - check_in).days
        total = room.pricePerNight * nights
        serializer.save(user=self.request.user, total_price=total)


class Register(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        payload = request.data.copy()
        email = str(payload.get("email", "")).strip().lower()
        if not email:
            return Response({"email": "Email is required."}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(email__iexact=email).exists():
            return Response({"email": "An account with this email already exists."}, status=status.HTTP_400_BAD_REQUEST)
        payload["email"] = email
        payload["username"] = email
        serializer = self.get_serializer(data=payload)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            "user": {"id": user.id, "username": user.username, "email": user.email, "full_name": user.full_name},
            "token": token.key,
        }, status=status.HTTP_201_CREATED)


class Login(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        email = str(request.data.get("email") or request.data.get("username") or "").strip().lower()
        password = request.data.get("password", "")
        user = authenticate(request, username=email, password=password)
        if user is None:
            raise AuthenticationFailed("Invalid email or password.")
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            "user": {"id": user.id, "username": user.username, "email": user.email, "full_name": user.full_name},
            "token": token.key,
        })


class CurrentUser(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({"id": user.id, "email": user.email, "full_name": user.full_name})

    def patch(self, request):
        user = request.user
        full_name = request.data.get("full_name", user.full_name)
        email = str(request.data.get("email", user.email)).strip().lower()
        if not email:
            raise ValidationError({"email": "Email is required."})
        if User.objects.exclude(pk=user.pk).filter(email__iexact=email).exists():
            raise ValidationError({"email": "This email is already in use."})
        user.full_name = full_name
        user.email = email
        user.username = email
        user.save(update_fields=["full_name", "email", "username"])
        return Response({"id": user.id, "email": user.email, "full_name": user.full_name})


class UserList(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = User.objects.all()


class UserDetail(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if self.request.user.is_staff:
            return User.objects.all()
        return User.objects.filter(pk=self.request.user.pk)