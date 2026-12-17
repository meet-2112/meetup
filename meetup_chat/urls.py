"""MeetUp Chat main URL configuration."""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('posts.urls')),
    path('accounts/', include('accounts.urls')),
    path('chat/', include('chat.urls')),
    path('notifications/', include('notifications.urls')),
    path('discovery/', include('discovery.urls')),
    # DRF API endpoints
    path('api/accounts/', include('accounts.api_urls')),
    path('api/posts/', include('posts.api_urls')),
    path('api/chat/', include('chat.api_urls')),
    path('api/notifications/', include('notifications.api_urls')),
    path('api/discovery/', include('discovery.api_urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
