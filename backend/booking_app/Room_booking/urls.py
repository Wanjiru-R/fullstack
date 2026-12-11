from django.urls import path
from Room_booking import views
from rest_framework.urlpatterns import format_suffix_patterns



urlpatterns = [
    path("login/", views.Login.as_view(), name="login"),
    path("register/", views.Register.as_view(), name="register"),
    path("me/", views.CurrentUser.as_view(), name="current-user"),
    path("rooms/", views.RoomList.as_view(), name="room-list"),
    path("rooms/<int:pk>/", views.RoomDetail.as_view(), name="room-detail"),
    path("bookings/", views.BookingList.as_view(), name="booking-list"),
    path("occupied-dates/", views.OccupiedDatesList.as_view(), name="occupieddate-list"),
    path("users/", views.UserList.as_view(), name="user-list"),
    path("users/<int:pk>/", views.UserDetail.as_view(), name="user-detail"),
]


urlpatterns = format_suffix_patterns(urlpatterns)

from django.conf import settings #configure media files
from django.conf.urls.static import static

if settings.DEBUG:  # Serve media files during development
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)