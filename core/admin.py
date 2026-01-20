from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'role', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        ('Маълумоти иловагӣ', {'fields': ('role', 'phone_number', 'avatar')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Маълумоти иловагӣ', {'fields': ('role', 'phone_number', 'avatar')}),
    )
