from django import forms
from .models import Post, sanitize_html

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['title', 'slug', 'content', 'published']
        widgets = {
            'content': forms.HiddenInput()
        }
    def clean_content(self):
        content = self.cleaned_data['content']
        return sanitize_html(content)
