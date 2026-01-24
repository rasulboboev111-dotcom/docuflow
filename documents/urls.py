from django.urls import path
from . import views, views_onlyoffice

urlpatterns = [
    path('', views.document_list, name='document_list'),
    path('create/', views.create_document, name='create_document'),
    path('archive/', views.archive_list, name='archive_list'),
    path('<int:pk>/', views.document_detail, name='document_detail'),
    path('<int:pk>/sign/', views.sign_document, name='sign_document'),
    path('<int:pk>/preview/', views.document_preview, name='document_preview'),
    path('<int:pk>/reject/', views.reject_document, name='reject_document'),
    path('<int:pk>/delete/', views.delete_document, name='delete_document'),
    
    # OnlyOffice
    path('<int:pk>/edit/', views_onlyoffice.editor_view, name='onlyoffice_editor'),
    path('<int:pk>/callback/', views_onlyoffice.callback_view, name='onlyoffice_callback'),
]
