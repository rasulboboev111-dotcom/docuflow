from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('roles/', views.roles_list, name='roles_list'),
    path('monitoring/', views.monitoring_list, name='monitoring_list'),
    path('reports/', views.reports_list, name='reports_list'),
]
