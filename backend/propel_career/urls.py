"""
Propel Career Advancement — URL Configuration
"""
from django.contrib import admin
from django.conf import settings
from django.urls import path, include

handler404 = 'api.site_views.not_found'

urlpatterns = [
    path(settings.ADMIN_PATH, admin.site.urls),
    path('api/', include('api.urls')),
]
