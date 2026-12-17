"""Discovery URL patterns."""

from django.urls import path
from . import views

urlpatterns = [
    path('', views.discovery_view, name='discovery'),
    path('nearby/', views.nearby_users_view, name='nearby_users'),
    path('api/nearby-users/', views.nearby_users_api_view, name='nearby_users_api'),
    path('toggle/', views.toggle_discovery_view, name='toggle_discovery'),
    path('update-location/', views.update_location_view, name='update_location'),
    path('update-radius/', views.update_radius_view, name='update_radius'),
    path('encounter/<int:pk>/', views.encounter_detail_view, name='encounter_detail'),
    path('encounter/<int:pk>/accept/', views.accept_encounter_view, name='accept_encounter'),
    path('encounter/<int:pk>/decline/', views.decline_encounter_view, name='decline_encounter'),
]
