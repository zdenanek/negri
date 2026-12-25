from django.urls import path
from . import views
from .views import BikeCreateView, BikeUpdateView, BikeDeleteView, update_owner, PartCreateView, PartUpdateView, PartDeleteView, EquipmentCreateView, \
    EquipmentUpdateView, EquipmentDeleteView

urlpatterns = [
    path('bike-list/', views.BikeListView.as_view(), name='bike-list'),
    path('bike/add/', BikeCreateView.as_view(), name='bike-add'),
    path('bike/update/<int:pk>/', BikeUpdateView.as_view(), name='bike-update'),
    path('bike/delete/<int:pk>/', BikeDeleteView.as_view(), name='bike-delete'),
    path('part-list/', views.PartListView.as_view(), name='part-list'),
    path('part/add/', PartCreateView.as_view(), name='part-add'),
    path('part/update/<int:pk>/', PartUpdateView.as_view(), name='part-update'),
    path('part/delete/<int:pk>/', PartDeleteView.as_view(), name='part-delete'),
    path('equipment-list/', views.EquipmentListView.as_view(), name='equipment-list'),
    path('equipment/add/', EquipmentCreateView.as_view(), name='equipment-add'),
    path('equipment/update/<int:pk>/', EquipmentUpdateView.as_view(), name='equipment-update'),
    path('equipment/delete/<int:pk>/', EquipmentDeleteView.as_view(), name='equipment-delete'),
    path('<str:model_type>/<int:item_id>/update-owner/', update_owner, name='update-owner'),
    path('<str:model_type>/<int:item_id>/borrow/', views.loan_request, name='loan-request'),
    path('loans/', views.loans, name='loans'),
    path('loans/<int:pk>/<str:action>/', views.loan_action, name='loan-action'),
    path('borrowed-items/', views.BorrowedItemsListView.as_view(), name='borrowed-items-list'),
    path('nabidka.json', views.offer, name='offer'),
    path('calendar/', views.calendar_view, name='calendar'),
]