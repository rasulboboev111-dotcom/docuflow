from django.urls import path
from . import views

urlpatterns = [
    path('phones/', views.phone_list, name='phone_list'),
    path('phones/add/', views.phone_create, name='phone_create'),
    path('phones/<int:pk>/edit/', views.phone_update, name='phone_update'),
    path('phones/import/', views.import_phones, name='import_phones'),
    path('phones/<int:pk>/delete/', views.phone_delete, name='phone_delete'),
    path('export/', views.export_phones, name='export_phones'),
]
