from django.contrib.auth.hashers import make_password
from rest_framework import serializers

from .models import Booking, OccupiedDate, Room, RoomImage, User


class RoomImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomImage
        fields = ["id", "image", "caption"]


class OccupiedDateSerializer(serializers.ModelSerializer):
    class Meta:
        model = OccupiedDate
        fields = ["id", "room", "date"]
        read_only_fields = ["id"]


class RoomSerializer(serializers.ModelSerializer):
    images = RoomImageSerializer(many=True, read_only=True)

    class Meta:
        model = Room
        fields = [
            "id", "name", "type", "pricePerNight", "currency",
            "maxOccupancy", "description", "images",
        ]


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "full_name", "password"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        validated_data["password"] = make_password(validated_data["password"])
        return User.objects.create(**validated_data)


class BookingSerializer(serializers.ModelSerializer):
    room_details = RoomSerializer(source="room", read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id", "room", "room_details", "check_in", "check_out",
            "total_price", "payment_status", "created_at",
        ]
        read_only_fields = ["id", "total_price", "payment_status", "created_at"]