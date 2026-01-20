from django.contrib import admin
from .models import MobilePhone

@admin.register(MobilePhone)
class MobilePhoneAdmin(admin.ModelAdmin):
    list_display = ('device_name', 'serial_number', 'user', 'phone_number', 'status')
    list_filter = ('status',)
    search_fields = ('device_name', 'serial_number', 'phone_number')
