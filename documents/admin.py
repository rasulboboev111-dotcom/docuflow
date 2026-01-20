from django.contrib import admin
from .models import Document, Signature

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'doc_type', 'status', 'creator', 'created_at')
    list_filter = ('doc_type', 'status')
    search_fields = ('title',)

@admin.register(Signature)
class SignatureAdmin(admin.ModelAdmin):
    list_display = ('document', 'user', 'signed_at', 'is_valid')
