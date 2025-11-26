"""URL configuration for the app."""

from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('pdf-splitter/', views.pdf_splitter, name='pdf_splitter'),
    path('pdf-splitter/preview/', views.pdf_preview, name='pdf_preview'),
    path('pdf-splitter/download/', views.pdf_download, name='pdf_download'),
    path('powerpoint-builder/', views.powerpoint_builder, name='powerpoint_builder'),
]
