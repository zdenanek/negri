from django.shortcuts import render
from django.views.generic import ListView, DetailView, CreateView, UpdateView


class PostListView(ListView):
    pass

class PostDetailView(DetailView):
    pass

class PostCreateView(CreateView):
    pass

class PostUpdateView(UpdateView):
    pass

class CommentListView(ListView):
    pass

class CommentDetailView(DetailView):
    pass

class CommentCreateView(CreateView):
    pass

class CommentUpdateView(UpdateView):
    pass
