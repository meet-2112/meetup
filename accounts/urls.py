"""Accounts URL patterns."""

from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/<str:username>/', views.profile_view, name='profile'),
    path('profile/<str:username>/edit/', views.edit_profile_view, name='edit_profile'),
    path('profile/<str:username>/followers/', views.followers_view, name='followers'),
    path('profile/<str:username>/following/', views.following_view, name='following'),
    path('profile/<str:username>/follow/', views.follow_toggle_view, name='follow_toggle'),
    path('profile/<str:username>/block/', views.block_user_view, name='block_user'),
    path('profile/<str:username>/unblock/', views.unblock_user_view, name='unblock_user'),
    path('profile/<str:username>/report/', views.report_user_view, name='report_user'),
    path('explore/', views.explore_view, name='explore'),
    path('settings/', views.settings_view, name='settings'),
]
