"""Accounts API URLs."""

from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import api_views

urlpatterns = [
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('me/', api_views.current_user_view, name='api_me'),
    path('users/', api_views.user_search_view, name='api_user_search'),
    path('users/<str:username>/', api_views.user_detail_view, name='api_user_detail'),
]
