"""Accounts API views."""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Q
from .models import User
from .serializers import UserPublicSerializer


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def current_user_view(request):
    serializer = UserPublicSerializer(request.user, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_detail_view(request, username):
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        return Response({'error': 'Not found'}, status=404)
    serializer = UserPublicSerializer(user, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_search_view(request):
    q = request.GET.get('q', '').strip()
    if not q:
        return Response({'users': []})
    users = User.objects.filter(
        Q(username__icontains=q) | Q(display_name__icontains=q)
    ).exclude(pk=request.user.pk)[:10]
    serializer = UserPublicSerializer(users, many=True, context={'request': request})
    return Response({'users': serializer.data})
