from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from .models import Post
from .forms import PostForm
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import os
from django.utils.crypto import get_random_string
from django.views.decorators.http import require_POST


class HomePageView(ListView):
    model = Post
    template_name = "homepage.html"
    context_object_name = 'posts'
    queryset = Post.objects.filter(published=True).order_by('-created_at')[:5]

class PostListView(ListView):
    model = Post
    template_name = 'blog/post_list.html'
    context_object_name = 'posts'
    queryset = Post.objects.filter(published=True)

class PostDetailView(DetailView):
    model = Post
    template_name = 'blog/post_detail.html'
    context_object_name = 'post'

class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'
    success_url = reverse_lazy('post-list')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)
    
class PostUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'blog/post_form.html'
    success_url = reverse_lazy('post-list')

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author or self.request.user.is_superuser
    
class PostDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Post
    template_name = 'blog/post_confirm_delete.html'
    success_url = reverse_lazy('post-list')

    def test_func(self):
        post = self.get_object()
        return self.request.user == post.author or self.request.user.is_superuser

@csrf_exempt
def quill_image_upload(request):
    print(">>> quill_image_upload CALLED")
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Method not allowed'}, status=405)
    
    image = request.FILES.get('image')
    if not image:
        return JsonResponse({'success': False, 'error': 'No file uploaded'})
    
    upload_path = os.path.join(settings.MEDIA_ROOT, 'blog', image.name)
    with open(upload_path, 'wb+') as f:
        for chunk in image.chunks():
            f.write(chunk)
    
    return JsonResponse({'success': True, 'url': settings.MEDIA_URL + 'blog/' + image.name})
