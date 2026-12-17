"""Chat views."""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages

from accounts.models import User
from .models import Conversation, Message


@login_required
def conversation_list_view(request):
    """List all conversations for the current user."""
    conversations = request.user.conversations.prefetch_related('participants').order_by('-updated_at')
    conv_data = []
    for conv in conversations:
        other = conv.get_other_participant(request.user)
        if other:
            conv_data.append({
                'conversation': conv,
                'other_user': other,
                'last_message': conv.get_last_message(),
                'unread_count': conv.get_unread_count(request.user),
            })
    return render(request, 'chat/conversation_list.html', {'conv_data': conv_data})


@login_required
def chat_room_view(request, username):
    """Open or create a private chat with another user."""
    other_user = get_object_or_404(User, username=username)
    if other_user == request.user:
        messages.error(request, "You can't chat with yourself.")
        return redirect('conversation_list')

    # Check block status
    if request.user.has_blocked(other_user) or other_user.has_blocked(request.user):
        messages.error(request, 'You cannot chat with this user.')
        return redirect('conversation_list')

    conversation, created = Conversation.get_or_create_conversation(request.user, other_user)

    # Get message history
    chat_messages = conversation.messages.select_related('sender').all()

    # Mark messages as read
    for msg in chat_messages.filter(is_read=False).exclude(sender=request.user):
        msg.mark_as_read()

    # Prepare sidebar conversations
    user_conversations = []
    for conv in request.user.conversations.prefetch_related('participants').order_by('-updated_at'):
        other = conv.get_other_participant(request.user)
        if other:
            user_conversations.append({
                'conv': conv,
                'other_user': other,
            })

    return render(request, 'chat/chat_room.html', {
        'conversation': conversation,
        'other_user': other_user,
        'messages': chat_messages,
        'user_conversations': user_conversations,
    })


@login_required
def get_messages_api(request, conversation_id):
    """API endpoint to get messages for a conversation."""
    conversation = get_object_or_404(Conversation, pk=conversation_id)
    if not conversation.participants.filter(pk=request.user.pk).exists():
        return JsonResponse({'error': 'Forbidden'}, status=403)

    msgs = conversation.messages.select_related('sender').order_by('created_at')
    data = [{
        'id': m.pk,
        'content': m.content,
        'sender': m.sender.username,
        'sender_display': m.sender.get_display_name(),
        'sender_avatar': m.sender.get_avatar_url(),
        'is_own': m.sender == request.user,
        'is_read': m.is_read,
        'timestamp': m.created_at.strftime('%H:%M'),
        'date': m.created_at.strftime('%b %d, %Y'),
    } for m in msgs]
    return JsonResponse({'messages': data})
