"""URL configuration for topowerpoint project."""

from django.urls import path, include

urlpatterns = [
    path('', include('app.urls')),
]
