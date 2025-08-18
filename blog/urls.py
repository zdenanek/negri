from django.urls import path
from .views import PostListView, PostDetailView, PostCreateView, PostDeleteView, PostUpdateView
from . import views

urlpatterns = [
    path('', PostListView.as_view(), name='post-list'),
    path('upload_image/', views.quill_image_upload, name='quill_image_upload'),
    path('create/', PostCreateView.as_view(), name='post-create'),
    path('<slug:slug>/edit/', PostUpdateView.as_view(), name='post-update'),
    path('<slug:slug>/delete/', PostDeleteView.as_view(), name='post-delete'),
    path('<slug:slug>/', PostDetailView.as_view(), name='post-detail'),
    path('post/add/', PostCreateView.as_view(), name='post-add'),
    path('post/<slug:slug>/add-comment/', views.add_comment, name='add_comment'),
]
