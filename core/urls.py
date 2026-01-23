from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('roles/', views.roles_list, name='roles_list'),
    path('monitoring/', views.monitoring_list, name='monitoring_list'),
    path('reports/', views.reports_list, name='reports_list'),
    path('users/', views.user_list, name='user_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/<int:pk>/edit/', views.user_edit, name='user_edit'),
    path('users/<int:pk>/delete/', views.user_delete, name='user_delete'),
    path('audit/', views.audit_list, name='audit_list'),
    path('audit/clear/', views.audit_clear, name='audit_clear'),
]
