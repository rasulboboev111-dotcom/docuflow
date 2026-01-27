from django.urls import path
from . import views, views_onlyoffice

urlpatterns = [
    path('', views.document_list, name='document_list'),
    path('create/', views.create_document, name='create_document'),
    path('archive/', views.archive_list, name='archive_list'),
    path('<int:pk>/', views.document_detail, name='document_detail'),
    path('<int:pk>/sign/', views.sign_document, name='sign_document'),
    path('<int:pk>/sign-drag/', views.document_sign_view, name='document_sign_drag'),
    path('<int:pk>/finalize-api/', views.document_finalize_api, name='document_finalize_api'),
    path('<int:pk>/page-preview/', views.document_page_preview, name='document_page_preview'),
    path('<int:pk>/file-proxy/', views.document_file_proxy, name='document_proxy'),
    path('<int:pk>/preview/', views.document_preview, name='document_preview'),
    path('<int:pk>/reject/', views.reject_document, name='reject_document'),
    path('<int:pk>/delete/', views.delete_document, name='delete_document'),
    
    # OnlyOffice
    path('<int:pk>/edit/', views_onlyoffice.editor_view, name='onlyoffice_editor'),
    path('<int:pk>/callback/', views_onlyoffice.callback_view, name='onlyoffice_callback'),
    path('<int:pk>/qr-image/', views_onlyoffice.document_qr_image, name='document_qr_image'),
    path('<int:pk>/plugin/config.json', views_onlyoffice.plugin_config_view, name='onlyoffice_plugin_config'),
    path('<int:pk>/plugin/index.html', views_onlyoffice.plugin_index_view, name='onlyoffice_plugin_index'),
    path('<int:pk>/plugin/translations/langs.json', views_onlyoffice.plugin_langs_view, name='onlyoffice_plugin_langs'),
    path('user-signature-image/', views_onlyoffice.user_signature_image, name='user_signature_image'),
]
