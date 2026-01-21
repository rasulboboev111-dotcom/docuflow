from django.contrib import admin
from .models import MobilePhone

@admin.register(MobilePhone)
class MobilePhoneAdmin(admin.ModelAdmin):
    list_display = ('protocol_number', 'device_name', 'company_name', 'quantity', 'status')
    list_filter = ('status', 'lo_status')
    search_fields = ('device_name', 'serial_number', 'protocol_number', 'company_name')
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('device_name', 'serial_number', 'user', 'phone_number', 'status')
        }),
        ('Protocol & Company', {
            'fields': ('protocol_number', 'conclusion_date', 'company_name', 'product_names', 'quantity')
        }),
        ('Manufacturing & Payment', {
            'fields': ('basis_documents', 'manufacturer', 'lab_fee', 'lo_status')
        }),
        ('Device Details', {
            'fields': ('device_model', 'gost_parameters', 'brand_samsung', 'brand_apple', 'brand_china', 'notes')
        }),
    )
