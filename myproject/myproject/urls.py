"""
URL configuration for myproject project.
"""
from django.urls import path, include
from django.contrib import admin
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Built-in Django Admin
    path('admin/', admin.site.urls),

    # Main App URLs
    path('', include('myapp.urls')),

    # Root redirect to home
    path('', RedirectView.as_view(url='/home/', permanent=False)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
