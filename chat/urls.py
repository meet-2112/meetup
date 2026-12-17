"""Chat URL patterns."""

from django.urls import path
from . import views

urlpatterns = [
    path('', views.conversation_list_view, name='conversation_list'),
    path('<str:username>/', views.chat_room_view, name='chat_room'),
    path('api/<int:conversation_id>/messages/', views.get_messages_api, name='get_messages'),
]
