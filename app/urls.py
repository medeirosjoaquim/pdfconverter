"""URL configuration for the app."""

from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('sitemap.xml', views.sitemap, name='sitemap'),
    path('robots.txt', views.robots, name='robots'),
    path('about/', views.about, name='about'),
    path('privacy-policy/', views.privacy_policy, name='privacy_policy'),
    path('pdf-splitter/', views.pdf_splitter, name='pdf_splitter'),
    path('pdf-splitter/preview/', views.pdf_preview, name='pdf_preview'),
    path('pdf-splitter/download/', views.pdf_download, name='pdf_download'),
    path('powerpoint-builder/', views.powerpoint_builder, name='powerpoint_builder'),
    path('pdf-mixer/', views.pdf_mixer, name='pdf_mixer'),
    path('pdf-mixer/upload/', views.pdf_mixer_upload, name='pdf_mixer_upload'),
    path('pdf-mixer/preview-page/', views.pdf_mixer_preview_page, name='pdf_mixer_preview_page'),
    path('pdf-mixer/merge/', views.pdf_mixer_merge, name='pdf_mixer_merge'),
    path('pdf-password-remover/', views.pdf_password_remover, name='pdf_password_remover'),
    path('pdf-password-remover/upload/', views.pdf_password_upload, name='pdf_password_upload'),
    path('pdf-password-remover/remove/', views.pdf_password_remove, name='pdf_password_remove'),
    path('pdf-to-text/', views.pdf_to_text, name='pdf_to_text'),
    path('pdf-to-text/extract/', views.pdf_text_extract, name='pdf_text_extract'),
    path('pdf-to-text/download/', views.pdf_text_download, name='pdf_text_download'),
    path('pdf-to-word/', views.pdf_to_word, name='pdf_to_word'),
    path('pdf-to-word/convert/', views.pdf_to_word_convert, name='pdf_to_word_convert'),
    path('markdown-to-pdf/', views.markdown_to_pdf, name='markdown_to_pdf'),
    path('markdown-to-pdf/render/', views.markdown_render, name='markdown_render'),
    path('markdown-to-pdf/generate/', views.markdown_generate_pdf, name='markdown_generate_pdf'),
]
