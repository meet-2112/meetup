"""Posts views."""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Q
from django.core.paginator import Paginator

from .models import Post, Like, Comment
from .forms import PostCreateForm, CommentForm


@login_required
def home_view(request):
    """Social feed showing posts from followed users + own posts."""
    following_ids = request.user.following.values_list('following_id', flat=True)
    posts = Post.objects.filter(
        Q(author_id__in=following_ids) | Q(author=request.user)
    ).select_related('author').prefetch_related('likes', 'comments')

    paginator = Paginator(posts, 12)
    page = request.GET.get('page', 1)
    posts_page = paginator.get_page(page)

    liked_post_ids = set(
        Like.objects.filter(user=request.user, post__in=posts_page.object_list).values_list('post_id', flat=True)
    )
    for post in posts_page:
        post.user_has_liked = post.pk in liked_post_ids

    comment_form = CommentForm()
    return render(request, 'posts/home.html', {
        'posts': posts_page,
        'comment_form': comment_form,
    })


@login_required
def create_post_view(request):
    if request.method == 'POST':
        form = PostCreateForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            messages.success(request, 'Post created successfully!')
            return redirect('home')
    else:
        form = PostCreateForm()
    return render(request, 'posts/create_post.html', {'form': form})


@login_required
def post_detail_view(request, pk):
    post = get_object_or_404(Post, pk=pk)
    # Check if viewer is blocked
    if post.author.has_blocked(request.user):
        messages.error(request, 'You are not allowed to view this post.')
        return redirect('home')

    comment_form = CommentForm()
    comments = post.comments.select_related('author').all()
    is_liked = post.is_liked_by(request.user)
    return render(request, 'posts/post_detail.html', {
        'post': post,
        'comments': comments,
        'comment_form': comment_form,
        'is_liked': is_liked,
    })


@login_required
def delete_post_view(request, pk):
    post = get_object_or_404(Post, pk=pk, author=request.user)
    post.delete()
    messages.success(request, 'Post deleted.')
    return redirect('profile', username=request.user.username)


@login_required
@require_POST
def like_toggle_view(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author.has_blocked(request.user):
        return JsonResponse({'error': 'Forbidden'}, status=403)

    like, created = Like.objects.get_or_create(post=post, user=request.user)
    if not created:
        like.delete()
        liked = False
    else:
        liked = True

    return JsonResponse({
        'liked': liked,
        'likes_count': post.get_likes_count(),
    })


@login_required
@require_POST
def add_comment_view(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if post.author.has_blocked(request.user):
        return JsonResponse({'error': 'Forbidden'}, status=403)

    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return JsonResponse({
            'success': True,
            'comment': {
                'id': comment.pk,
                'author': comment.author.get_display_name(),
                'author_username': comment.author.username,
                'author_avatar': comment.author.get_avatar_url(),
                'text': comment.text,
                'created_at': comment.created_at.strftime('%b %d, %Y'),
            }
        })
    return JsonResponse({'error': 'Invalid comment'}, status=400)


@login_required
def delete_comment_view(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    if comment.author == request.user or comment.post.author == request.user:
        post_pk = comment.post.pk
        comment.delete()
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Forbidden'}, status=403)
