from django.urls import path

from .views import PostDeleteView, PostDetailView, PostListView

# Kronika končí, články se stěhují na negri.cz. Do té doby jen čtení a mazání.
urlpatterns = [
    path('', PostListView.as_view(), name='post-list'),
    path('<slug:slug>/delete/', PostDeleteView.as_view(), name='post-delete'),
    path('<slug:slug>/', PostDetailView.as_view(), name='post-detail'),
]
