"""Posts forms."""

from django import forms
from django.core.exceptions import ValidationError
from .models import Post, Comment

ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
MAX_IMAGE_SIZE_MB = 10


class PostCreateForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ('image', 'caption')
        widgets = {
            'caption': forms.Textarea(attrs={
                'rows': 4,
                'maxlength': 2200,
                'placeholder': 'Write a caption...',
            }),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            ext = image.name.rsplit('.', 1)[-1].lower()
            if ext not in ALLOWED_IMAGE_EXTENSIONS:
                raise ValidationError(f'Unsupported image type. Allowed: {", ".join(ALLOWED_IMAGE_EXTENSIONS)}')
            if image.size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
                raise ValidationError(f'Image size must be under {MAX_IMAGE_SIZE_MB}MB.')
        return image


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('text',)
        widgets = {
            'text': forms.TextInput(attrs={
                'placeholder': 'Add a comment...',
                'maxlength': '1000',
            }),
        }
